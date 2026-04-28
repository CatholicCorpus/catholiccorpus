#!/usr/bin/env python3
"""
build_manifest.py — scan CatholicCorpus folder, write master_manifest.json + SUMMARY.md.

Walks every task folder, records each downloaded file's path/size/mtime,
groups by task, computes totals, and renders a markdown summary.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parent

# Task folders are auto-discovered: any top-level folder matching NN_*
# is treated as a task. This avoids having to hand-edit this list each
# time a new task is added.
import re as _re

def _discover_task_dirs() -> list:
    pattern = _re.compile(r"^\d{2}_")
    found = [p.name for p in ROOT.iterdir()
             if p.is_dir() and pattern.match(p.name)]
    return sorted(found)

TASK_DIRS = _discover_task_dirs()

# Files we never want in the manifest
SKIP_NAMES = {"download_script.py", "README.md", ".DS_Store", ".gitignore"}
SKIP_SUFFIXES = {".log", ".pyc", ".part"}
SKIP_DIRS = {"__pycache__", ".git", "logs"}

# Extensions we count as "content" (everything else is treated as auxiliary)
CONTENT_EXTS = {".pdf", ".epub", ".txt", ".html", ".htm", ".xml",
                ".json", ".docx", ".doc", ".djvu", ".md"}


def human_bytes(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{n} B"
        n /= 1024
    return f"{n:.1f} TB"


def should_skip(path: Path) -> bool:
    if path.name in SKIP_NAMES:
        return True
    if path.suffix.lower() in SKIP_SUFFIXES:
        return True
    if any(part in SKIP_DIRS for part in path.parts):
        return True
    return False


def scan_task(task_dir: Path) -> Dict:
    files: List[Dict] = []
    total_bytes = 0
    by_subfolder: Dict[str, Dict] = {}

    if not task_dir.exists():
        return {
            "task": task_dir.name,
            "exists": False,
            "file_count": 0,
            "total_bytes": 0,
            "total_human": "0 B",
            "subfolders": {},
            "files": [],
        }

    for path in sorted(task_dir.rglob("*")):
        if not path.is_file() or should_skip(path):
            continue

        try:
            stat = path.stat()
        except OSError:
            continue

        rel = path.relative_to(task_dir)
        sub = rel.parts[0] if len(rel.parts) > 1 else "_root"

        entry = {
            "path": str(rel),
            "bytes": stat.st_size,
            "human_size": human_bytes(stat.st_size),
            "ext": path.suffix.lower(),
            "is_content": path.suffix.lower() in CONTENT_EXTS,
            "mtime": int(stat.st_mtime),
        }
        files.append(entry)
        total_bytes += stat.st_size

        if sub not in by_subfolder:
            by_subfolder[sub] = {"file_count": 0, "bytes": 0, "content_count": 0}
        by_subfolder[sub]["file_count"] += 1
        by_subfolder[sub]["bytes"] += stat.st_size
        if entry["is_content"]:
            by_subfolder[sub]["content_count"] += 1

    # add human sizes to subfolder summary
    for sub in by_subfolder.values():
        sub["human_size"] = human_bytes(sub["bytes"])

    return {
        "task": task_dir.name,
        "exists": True,
        "file_count": len(files),
        "content_count": sum(1 for f in files if f["is_content"]),
        "total_bytes": total_bytes,
        "total_human": human_bytes(total_bytes),
        "subfolders": by_subfolder,
        "files": files,
    }


def main():
    print(f"Scanning {ROOT} ...")
    manifest = {
        "generated_at": int(time.time()),
        "generated_at_iso": time.strftime("%Y-%m-%d %H:%M:%S %Z", time.localtime()),
        "root": ".",
        "tasks": {},
        "totals": {"file_count": 0, "content_count": 0, "total_bytes": 0},
    }

    for tname in TASK_DIRS:
        info = scan_task(ROOT / tname)
        manifest["tasks"][tname] = info
        manifest["totals"]["file_count"] += info["file_count"]
        manifest["totals"]["content_count"] += info.get("content_count", 0)
        manifest["totals"]["total_bytes"] += info["total_bytes"]
        print(f"  {tname}: {info['file_count']} files, {info['total_human']}")

    manifest["totals"]["total_human"] = human_bytes(manifest["totals"]["total_bytes"])

    out_json = ROOT / "master_manifest.json"
    out_json.write_text(json.dumps(manifest, indent=2))
    print(f"\nWrote {out_json}")

    # Render SUMMARY.md
    md = []
    md.append("# CatholicCorpus — Build Summary\n")
    md.append(f"_Generated: {manifest['generated_at_iso']}_\n")
    md.append("## Totals\n")
    md.append(f"- **Total files:** {manifest['totals']['file_count']:,}")
    md.append(f"- **Content files (.pdf/.epub/.txt/.html/etc.):** {manifest['totals']['content_count']:,}")
    md.append(f"- **Total size:** {manifest['totals']['total_human']}\n")

    md.append("## By Task\n")
    md.append("| Task | Files | Content | Size |")
    md.append("|------|------:|--------:|-----:|")
    for tname in TASK_DIRS:
        t = manifest["tasks"][tname]
        if not t["exists"]:
            md.append(f"| {tname} | — | — | (missing) |")
        else:
            md.append(f"| {tname} | {t['file_count']} | {t.get('content_count', 0)} | {t['total_human']} |")
    md.append("")

    md.append("## Subfolder Breakdown\n")
    for tname in TASK_DIRS:
        t = manifest["tasks"][tname]
        if not t["exists"] or not t["subfolders"]:
            continue
        md.append(f"### {tname}\n")
        md.append("| Subfolder | Files | Content | Size |")
        md.append("|-----------|------:|--------:|-----:|")
        for sub, info in sorted(t["subfolders"].items()):
            md.append(f"| {sub} | {info['file_count']} | {info['content_count']} | {info['human_size']} |")
        md.append("")

    out_md = ROOT / "SUMMARY.md"
    out_md.write_text("\n".join(md))
    print(f"Wrote {out_md}")


if __name__ == "__main__":
    main()
