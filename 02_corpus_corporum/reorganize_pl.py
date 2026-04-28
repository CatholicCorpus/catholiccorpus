#!/usr/bin/env python3
"""
reorganize_pl.py — Split the flat Patrologia Latina folder into alphabetical subfolders.

Hugging Face Datasets has a 10,000 files per directory limit. The PL folder has ~17,000 files.
This script reorganizes them into subfolders by first letter (A/, B/, C/, etc.) while keeping
related files together (.xml, .pos.xml, .source.json triples stay in the same subfolder).

Usage:
    python3 reorganize_pl.py              # Reorganize in place
    python3 reorganize_pl.py --dry-run    # Show what would happen

This is idempotent: files already in subfolders are left alone.
"""
import os
import re
import shutil
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
PL_DIR = TASK_DIR / "Patrologia Latina (Migne)"


def get_subfolder_name(filename: str) -> str:
    """Determine subfolder based on first character of filename."""
    first = filename[0].upper() if filename else "_"
    if first.isalpha():
        return first
    return "_other"


def main():
    dry_run = "--dry-run" in sys.argv

    if not PL_DIR.exists():
        print(f"Patrologia Latina directory not found at: {PL_DIR}")
        sys.exit(1)

    # Get all files directly in PL_DIR (not already in subfolders)
    files = [f for f in PL_DIR.iterdir() if f.is_file()]

    if not files:
        print("No files to reorganize (all may already be in subfolders).")
        return

    print(f"Found {len(files)} files to reorganize into subfolders.")
    if dry_run:
        print("DRY-RUN: No files will be moved.\n")

    moved = 0
    by_folder = {}

    for f in sorted(files):
        subfolder = get_subfolder_name(f.name)
        target_dir = PL_DIR / subfolder
        target = target_dir / f.name

        by_folder.setdefault(subfolder, 0)
        by_folder[subfolder] += 1

        if not dry_run:
            target_dir.mkdir(exist_ok=True)
            f.rename(target)
        moved += 1

    print(f"\n{'Would move' if dry_run else 'Moved'}: {moved} files into {len(by_folder)} subfolders:")
    for folder, count in sorted(by_folder.items()):
        print(f"  {folder}/: {count} files")

    if not dry_run:
        print("\nDone. Run 'python3 build_manifest.py' from the corpus root to update the manifest.")


if __name__ == "__main__":
    main()
