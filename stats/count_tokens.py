#!/usr/bin/env python3
"""
tokenize.py -- Compute token counts for the entire CatholicCorpus.

Uses the GPT-2 tokenizer (the de facto convention for reporting corpus sizes
in The Pile, FineWeb, Common Corpus, and similar projects).

Produces:
  - stats/token_counts.json (machine-readable)
  - stats/token_counts.md (human-readable summary)

The script processes text files from the text_extraction/extracted/ layer if
available, otherwise falls back to raw .txt and .xml files in the task folders.

Usage:
    pip install tiktoken
    python3 stats/count_tokens.py              # Full run
    python3 stats/count_tokens.py --task 03    # Single task (prefix match)
    python3 stats/count_tokens.py --resume     # Skip already-counted files

Runtime: Expect 1-3 hours for the full corpus depending on disk speed.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
import time
from pathlib import Path
from typing import Optional

# Paths
SCRIPT_DIR = Path(__file__).resolve().parent
CORPUS_ROOT = SCRIPT_DIR.parent
EXTRACTED_DIR = CORPUS_ROOT / "text_extraction" / "extracted"
OUTPUT_JSON = SCRIPT_DIR / "token_counts.json"
OUTPUT_MD = SCRIPT_DIR / "token_counts.md"
STATE_FILE = SCRIPT_DIR / ".tokenize_state.json"

# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(SCRIPT_DIR / "tokenize.log"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger(__name__)

# Language detection heuristics (simple, based on collection knowledge)
TASK_LANGUAGES = {
    "01_git_repos": {"Latin": 0.4, "Greek": 0.3, "English": 0.2, "Other": 0.1},
    "02_corpus_corporum": {"Latin": 0.85, "Greek": 0.1, "Other": 0.05},
    "03_gutenberg": {"English": 1.0},
    "04_direct_downloads": {"Latin": 0.4, "Greek": 0.3, "English": 0.3},
    "05_ccel": {"English": 1.0},
    "06_catholic_encyclopedia": {"English": 1.0},
    "07_latin_and_franciscan": {"Latin": 1.0},
    "08_liturgical_and_hymns": {"Latin": 0.7, "English": 0.3},
    "09_archive_and_misc": {"Latin": 0.6, "English": 0.4},
    "11_catholic_bible": {"English": 0.7, "Latin": 0.3},
    "12_english_catholic_thinkers": {"English": 1.0},
    "13_mystics": {"English": 1.0},
    "14_liturgical_expansion": {"Latin": 1.0},
    "15_late_scholastics": {"Latin": 1.0},
    "16_patrologia_graeca": {"Greek": 0.7, "Latin": 0.3},
    "17_modern_magisterium": {"English": 0.7, "Latin": 0.3},
}

# Era classification by task
TASK_ERAS = {
    "01_git_repos": "Mixed",
    "02_corpus_corporum": "Patristic/Medieval",
    "03_gutenberg": "Mixed",
    "04_direct_downloads": "Mixed",
    "05_ccel": "Patristic",
    "06_catholic_encyclopedia": "Modern (reference)",
    "07_latin_and_franciscan": "Medieval/Scholastic",
    "08_liturgical_and_hymns": "Mixed (liturgical)",
    "09_archive_and_misc": "Medieval",
    "11_catholic_bible": "Mixed (scripture)",
    "12_english_catholic_thinkers": "Modern (19th-20th c.)",
    "13_mystics": "Counter-Reformation",
    "14_liturgical_expansion": "Mixed (liturgical)",
    "15_late_scholastics": "Counter-Reformation/Early Modern",
    "16_patrologia_graeca": "Patristic",
    "17_modern_magisterium": "Modern (20th-21st c.)",
}


def get_tokenizer():
    """Load GPT-2 tokenizer via tiktoken."""
    try:
        import tiktoken
    except ImportError:
        log.error("tiktoken not installed. Run: pip install tiktoken")
        sys.exit(1)
    return tiktoken.get_encoding("gpt2")


def discover_tasks(task_filter: Optional[str] = None) -> list:
    """Find task directories."""
    pattern = re.compile(r"^\d{2}_")
    tasks = [p.name for p in CORPUS_ROOT.iterdir()
             if p.is_dir() and pattern.match(p.name)]
    if task_filter:
        tasks = [t for t in tasks if t.startswith(task_filter)]
    return sorted(tasks)


def get_text_files(task_name: str) -> list:
    """Get text files for a task, preferring extracted text if available."""
    # Prefer extracted text layer
    extracted_task = EXTRACTED_DIR / task_name
    if extracted_task.exists():
        return sorted(extracted_task.rglob("*.txt"))

    # Fall back to raw files
    task_dir = CORPUS_ROOT / task_name
    text_files = []
    for ext in (".txt", ".xml", ".html", ".htm"):
        text_files.extend(task_dir.rglob(f"*{ext}"))

    # Filter out non-content files
    text_files = [f for f in text_files
                  if not f.name.startswith("_source")
                  and f.name != "download_script.py"
                  and not f.name.endswith(".pos.xml")
                  and "__pycache__" not in str(f)]
    return sorted(text_files)


def count_tokens_in_file(path: Path, tokenizer) -> int:
    """Count tokens in a single file."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
        # Strip XML tags for raw XML files
        if path.suffix.lower() == ".xml":
            text = re.sub(r"<[^>]+>", " ", text)
        tokens = tokenizer.encode(text)
        return len(tokens)
    except Exception as e:
        log.warning("  Could not tokenize %s: %s", path.name, e)
        return 0


def load_state() -> dict:
    """Load resume state."""
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {}


def save_state(state: dict):
    """Save resume state."""
    STATE_FILE.write_text(json.dumps(state))


def main():
    parser = argparse.ArgumentParser(description="Compute token counts for CatholicCorpus")
    parser.add_argument("--task", help="Only process tasks matching this prefix (e.g., '03')")
    parser.add_argument("--resume", action="store_true", help="Skip files already counted")
    args = parser.parse_args()

    tokenizer = get_tokenizer()
    tasks = discover_tasks(args.task)

    state = load_state() if args.resume else {}
    results = {
        "tokenizer": "gpt2",
        "tokenizer_library": "tiktoken",
        "computed_at": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "totals": {"tokens": 0, "files_counted": 0},
        "by_collection": {},
        "by_language": {},
        "by_era": {},
    }

    log.info("=" * 60)
    log.info("CatholicCorpus Token Count")
    log.info("Tokenizer: GPT-2 (via tiktoken)")
    log.info("Tasks: %s", ", ".join(tasks))
    log.info("=" * 60)

    start = time.time()

    for task_name in tasks:
        log.info("")
        log.info("TASK: %s", task_name)

        files = get_text_files(task_name)
        task_tokens = 0
        task_files = 0

        for f in files:
            file_key = str(f.relative_to(CORPUS_ROOT))
            if args.resume and file_key in state:
                task_tokens += state[file_key]
                task_files += 1
                continue

            tokens = count_tokens_in_file(f, tokenizer)
            task_tokens += tokens
            task_files += 1
            state[file_key] = tokens

            # Checkpoint every 100 files
            if task_files % 100 == 0:
                save_state(state)
                log.info("  [%d/%d] %s tokens so far...", task_files, len(files), f"{task_tokens:,}")

        save_state(state)

        results["by_collection"][task_name] = {
            "tokens": task_tokens,
            "files_counted": task_files,
        }
        results["totals"]["tokens"] += task_tokens
        results["totals"]["files_counted"] += task_files

        # Distribute tokens to languages (approximate)
        lang_dist = TASK_LANGUAGES.get(task_name, {"Other": 1.0})
        for lang, proportion in lang_dist.items():
            results["by_language"].setdefault(lang, 0)
            results["by_language"][lang] += int(task_tokens * proportion)

        # Distribute to era
        era = TASK_ERAS.get(task_name, "Unknown")
        results["by_era"].setdefault(era, 0)
        results["by_era"][era] += task_tokens

        log.info("  Total: %s tokens from %d files", f"{task_tokens:,}", task_files)

    elapsed = time.time() - start

    # Write JSON output
    OUTPUT_JSON.write_text(json.dumps(results, indent=2))
    log.info("")
    log.info("Wrote %s", OUTPUT_JSON)

    # Write markdown summary
    md = []
    md.append("# CatholicCorpus Token Counts\n")
    md.append(f"Computed: {results['computed_at']}")
    md.append(f"Tokenizer: GPT-2 (tiktoken)\n")
    md.append(f"## Overall\n")
    md.append(f"**{results['totals']['tokens']:,} tokens** across {results['totals']['files_counted']:,} files\n")
    md.append("## By Collection\n")
    md.append("| Collection | Tokens | Files |")
    md.append("|------------|-------:|------:|")
    for task, data in sorted(results["by_collection"].items()):
        md.append(f"| {task} | {data['tokens']:,} | {data['files_counted']:,} |")
    md.append("")
    md.append("## By Language (estimated)\n")
    md.append("| Language | Tokens | Percentage |")
    md.append("|----------|-------:|-----------:|")
    total = results["totals"]["tokens"] or 1
    for lang, tokens in sorted(results["by_language"].items(), key=lambda x: -x[1]):
        pct = tokens / total * 100
        md.append(f"| {lang} | {tokens:,} | {pct:.1f}% |")
    md.append("")
    md.append("## By Era (estimated)\n")
    md.append("| Era | Tokens | Percentage |")
    md.append("|-----|-------:|-----------:|")
    for era, tokens in sorted(results["by_era"].items(), key=lambda x: -x[1]):
        pct = tokens / total * 100
        md.append(f"| {era} | {tokens:,} | {pct:.1f}% |")
    md.append("")
    md.append(f"\nComputation time: {elapsed/60:.1f} minutes")

    OUTPUT_MD.write_text("\n".join(md))
    log.info("Wrote %s", OUTPUT_MD)
    log.info("")
    log.info("TOTAL: %s tokens", f"{results['totals']['tokens']:,}")
    log.info("Time: %.1f minutes", elapsed / 60)


if __name__ == "__main__":
    main()
