#!/usr/bin/env python3
"""
CatholicCorpus Task 11 — Catholic Bible + Commentaries

Fills a major gap: the corpus had no English Catholic Bible.

Contents:
  - Douay-Rheims Challoner (1899) — complete Bible
  - Haydock's Douay-Rheims (annotated Catholic study Bible)
  - Cornelius à Lapide's Great Commentary (English, Mossman tr.)

All items are WebSearch-verified archive.org IDs.
License: Public Domain (all works pre-1928).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR.parent))

from archive_helpers import archive_pdf_smart  # noqa: E402


def log(msg: str) -> None:
    print(msg, flush=True)


def try_items(out: Path, candidates, min_bytes: int = 200_000) -> int:
    count = 0
    for item, fname in candidates:
        log(f"  · {item}")
        dest = out / fname
        if dest.exists() and dest.stat().st_size >= min_bytes:
            log(f"    ✓ already present ({dest.stat().st_size} bytes)")
            count += 1
            continue
        if archive_pdf_smart(item, dest, min_bytes=min_bytes):
            log(f"    ✓ saved {fname}")
            count += 1
        time.sleep(2)
    return count


def get_douay_rheims(out: Path) -> int:
    candidates = [
        ("TheHolyBibleDouay-rheimsTranslationChallonerRevision1749-1752",
         "douay_rheims_challoner_1749_1752.pdf"),
        ("thebibledouayrhe08300gut",                       "douay_rheims_gutenberg.pdf"),
        ("douay-rheims-new-testament-1899-edition.",       "douay_rheims_nt_1899.pdf"),
        ("bible_dra_complete_2401_librivox",               "douay_rheims_american_1899.pdf"),
    ]
    return try_items(out, candidates, min_bytes=500_000)


def get_haydock(out: Path) -> int:
    candidates = [
        ("douay-rheims-bible-with-haydock-commentary-complete", "haydock_douay_rheims_complete.pdf"),
        ("TheHaydockBible",                                     "haydock_bible.pdf"),
        ("haydocks-bible",                                      "haydocks_douay_rheims.pdf"),
    ]
    return try_items(out, candidates, min_bytes=1_000_000)


def get_lapide(out: Path) -> int:
    candidates = [
        ("greatcommentaryo01lapi",                      "lapide_great_commentary_v01.pdf"),
        ("02775964.1383.emory.edu",                     "lapide_great_commentary_emory.pdf"),
        ("TheGreatCommentaryOfCorneliusALapideV1",      "lapide_matthew_v1.pdf"),
        ("TheGreatCommentaryOfCorneliusALapideV3",      "lapide_matthew_v3.pdf"),
        ("TheGreatCommentaryOfCorneliusALapideV7",      "lapide_corinthians_v7.pdf"),
        ("TheGreatCommentaryOfCorneliusALapideV8",      "lapide_corinthians_galatians_v8.pdf"),
        ("commentary00lapiuoft",                        "lapide_commentary_uoft.pdf"),
    ]
    return try_items(out, candidates, min_bytes=1_000_000)


TASKS = [
    ("douay_rheims",       "Douay-Rheims Bible (Challoner)", get_douay_rheims, 1),
    ("haydock",            "Haydock Annotated Bible",        get_haydock,      1),
    ("lapide_commentary",  "Cornelius à Lapide Commentary",  get_lapide,       3),
]


def main() -> int:
    print("=" * 70)
    print("CatholicCorpus Task 11 — Catholic Bible + Commentaries")
    print("=" * 70)

    summary = []
    for subfolder, title, fn, expected in TASKS:
        out = BASE_DIR / subfolder
        out.mkdir(parents=True, exist_ok=True)
        log(f"\n=== {title} → {subfolder}/ ===")
        got = fn(out)
        status = "✓" if got >= expected else ("⚠" if got > 0 else "✗")
        summary.append((status, subfolder, got, expected))
        log(f"  → {got} files (expected ≥{expected})")

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    for status, sub, got, exp in summary:
        print(f"  {status} {sub:<35} {got} files")
    print(f"\nTotal files: {sum(s[2] for s in summary)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
