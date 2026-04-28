#!/usr/bin/env python3
"""
download_script.py — Task 01: Clone Catholic text repositories from GitHub.

Clones five scholarly repositories containing Latin Church Fathers (CSEL),
Greek biblical texts (LXX, Byzantine Majority Text), the complete works of
Aquinas in Latin and English, and multilingual Bible translations (eBible).

Usage:
    python3 download_script.py

Idempotent: skips repos that already exist locally. To update, run git pull
inside each repo directory.
"""
import os
import subprocess
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent

REPOS = [
    {
        "name": "CSEL — Corpus Scriptorum Ecclesiasticorum Latinorum",
        "folder": "csel-dev",
        "url": "https://github.com/OpenGreekAndLatin/csel-dev.git",
        "description": "Critical editions of Latin Church Fathers (public domain, pre-1928)",
    },
    {
        "name": "Aquinas Opera Omnia — Complete Works (Latin-English)",
        "folder": "AquinasOperaOmnia",
        "url": "https://github.com/Geremia/AquinasOperaOmnia.git",
        "description": "Full works of Thomas Aquinas in bilingual Latin-English HTML",
    },
    {
        "name": "LXX Rahlfs 1935 — Septuagint",
        "folder": "LXX-Rahlfs-1935",
        "url": "https://github.com/eliranwong/LXX-Rahlfs-1935.git",
        "description": "Rahlfs Septuagint (1935) with morphological tagging. CC BY-NC-SA 4.0.",
    },
    {
        "name": "Robinson-Pierpont Byzantine Majority Text (2018)",
        "folder": "byzantine-majority-text",
        "url": "https://github.com/byztxt/byzantine-majority-text.git",
        "description": "Byzantine/Majority Greek NT text. Public domain (The Unlicense).",
    },
    {
        "name": "eBible — Multilingual Bible Translations",
        "folder": "ebible",
        "url": "https://github.com/BibleNLP/ebible.git",
        "description": "100+ Bible translations in USFM and plain text formats.",
    },
]


def clone_repo(repo: dict) -> bool:
    """Clone a repository if it doesn't already exist."""
    target = TASK_DIR / repo["folder"]

    if target.exists():
        print(f"  [SKIP] {repo['name']} — already exists at {repo['folder']}/")
        return False

    print(f"  [CLONE] {repo['name']}")
    print(f"          {repo['url']}")

    result = subprocess.run(
        ["git", "clone", "--depth", "1", repo["url"], str(target)],
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        print(f"  [ERROR] Clone failed: {result.stderr.strip()}")
        return False

    print(f"          Done — {repo['folder']}/")
    return True


def main():
    print("=" * 60)
    print("Task 01: Git Clone Repos")
    print("=" * 60)
    print()

    cloned = 0
    skipped = 0

    for repo in REPOS:
        if clone_repo(repo):
            cloned += 1
        else:
            skipped += 1
        print()

    print("=" * 60)
    print(f"Complete. Cloned: {cloned}, Already present: {skipped}")
    print("=" * 60)


if __name__ == "__main__":
    main()
