#!/usr/bin/env python3
"""
CatholicCorpus Task 5 v3 — CCEL + Summa (validated, with archive.org fallback)

v3 changes:
  - Summa now uses multiple archive.org items (Benziger 5-vol + complete 1-vol);
    the CCEL per-volume slugs were wrong, we don't retry them
  - Idempotent: skips any PDF already ≥ min_bytes
  - Exponential backoff on CCEL 5xx and archive.org 5xx
  - CCEL downloads retain the original simple flow (they work reliably)
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import requests

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR.parent))

from archive_helpers import archive_pdf_smart, download_with_retry  # noqa: E402

UA = {"User-Agent": "CatholicCorpus/1.0 (research; admin@catholiccorpus.org)"}
TIMEOUT = 180
CHUNK = 1 << 15


def log(msg: str) -> None:
    print(msg, flush=True)


def validate_pdf(path: Path, min_bytes: int = 200_000) -> bool:
    if not path.exists():
        return False
    if path.stat().st_size < min_bytes:
        log(f"    ✗ too small ({path.stat().st_size} bytes)")
        return False
    with path.open("rb") as fh:
        if not fh.read(8).startswith(b"%PDF"):
            log(f"    ✗ not a PDF")
            return False
    return True


def ccel_download(url: str, dest: Path, min_bytes: int = 200_000) -> bool:
    """CCEL is a direct download with simple retry."""
    if dest.exists() and dest.stat().st_size >= min_bytes:
        log(f"    ✓ already present ({dest.stat().st_size} bytes)")
        return True
    log(f"  → {url}")
    for attempt in range(3):
        try:
            r = requests.get(url, headers=UA, timeout=TIMEOUT, stream=True, allow_redirects=True)
        except requests.RequestException as e:
            log(f"    network {type(e).__name__}: retry in {5 * (attempt + 1)}s")
            time.sleep(5 * (attempt + 1))
            continue
        if r.status_code == 200:
            try:
                with dest.open("wb") as fh:
                    for chunk in r.iter_content(CHUNK):
                        if chunk:
                            fh.write(chunk)
            except Exception as e:
                log(f"    write error: {e}")
                if dest.exists():
                    dest.unlink()
                return False
            if validate_pdf(dest, min_bytes):
                return True
            if dest.exists():
                dest.unlink()
            return False
        if r.status_code in (429, 500, 502, 503, 504):
            wait = 5 * (attempt + 1)
            log(f"    HTTP {r.status_code}, backoff {wait}s")
            time.sleep(wait)
            continue
        log(f"    HTTP {r.status_code}, giving up")
        return False
    return False


# ─────────────────────────────────────────────────────────────────────────────

ANF_VOLUMES = [f"anf{n:02d}" for n in range(1, 11)]
NPNF1_VOLUMES = [f"npnf1{n:02d}" for n in range(1, 15)]
NPNF2_VOLUMES = [f"npnf2{n:02d}" for n in range(1, 15)]

# Devotional: (out_name, ccel_author_letter, ccel_author, ccel_slug)
DEVOTIONAL = [
    ("imitation_of_christ",      "k", "kempis",     "imitation"),
    ("confessions_augustine",    "a", "augustine",  "confessions"),
    ("interior_castle_teresa",   "t", "teresa",     "castle2"),
    ("way_of_perfection_teresa", "t", "teresa",     "way"),
    ("devout_life_francis",      "d", "desales",    "devout_life"),
    ("dark_night_john",          "j", "john_cross", "dark_night"),
    ("proslogion_anselm",        "a", "anselm",     "basic_works"),
]


def task_anf(out: Path) -> int:
    count = 0
    for slug in ANF_VOLUMES:
        url = f"https://www.ccel.org/ccel/s/schaff/{slug}/cache/{slug}.pdf"
        if ccel_download(url, out / f"{slug}.pdf"):
            count += 1
        time.sleep(1)
    return count


def task_npnf1(out: Path) -> int:
    count = 0
    for slug in NPNF1_VOLUMES:
        url = f"https://www.ccel.org/ccel/s/schaff/{slug}/cache/{slug}.pdf"
        if ccel_download(url, out / f"{slug}.pdf"):
            count += 1
        time.sleep(1)
    return count


def task_npnf2(out: Path) -> int:
    count = 0
    for slug in NPNF2_VOLUMES:
        url = f"https://www.ccel.org/ccel/s/schaff/{slug}/cache/{slug}.pdf"
        if ccel_download(url, out / f"{slug}.pdf"):
            count += 1
        time.sleep(1)
    return count


def task_summa(out: Path) -> int:
    """
    Summa Theologica via archive.org (the CCEL per-volume PDFs don't exist).
    Try the Benziger 5-vol Dominican translation, then the complete single-PDF item.
    Any 2+ of these is enough (there's lots of overlap).
    """
    count = 0
    # WebSearch-verified IDs. The 5-vol Benziger uses inconsistent slugs across
    # individual volumes; we try both common patterns + the verified extras.
    benziger = [
        # Verified-real (confirmed via WebSearch)
        ("summatheologica0004thom",       "summa_v4_thom.pdf"),
        ("summatheologicao011thom",       "summa_washbourne_benziger_v11.pdf"),
        ("SummaTheologicaThomasAquinas",  "summa_complete_alt.pdf"),
        ("in.ernet.dli.2015.126741",      "summa_dli_v1.pdf"),
        ("in.ernet.dli.2015.188679",      "summa_dli_pt3_v83.pdf"),
        # Plausible Benziger variants (some may be ghosts; circuit breaker handles it)
        ("summatheologicao0001thom",      "summa_vol1_benziger.pdf"),
        ("summatheologicao0002thom",      "summa_vol2_benziger.pdf"),
        ("summatheologicao0003thom",      "summa_vol3_benziger.pdf"),
        ("summatheologicao0005thom",      "summa_vol5_benziger.pdf"),
        ("summatheologi01thom",           "summa_v1_thom.pdf"),
    ]
    # Complete Dominican translation as a single large PDF (CCEL-derived)
    complete = [
        ("thomaquinasst.cmplt.littrfathengdomprov.benziger.ccel.org",
         "summa_complete_benziger_ccel.pdf"),
    ]

    for item, fname in complete:
        dest = out / fname
        if dest.exists() and dest.stat().st_size >= 5_000_000:
            log(f"  ✓ {fname} already present ({dest.stat().st_size / 1e6:.1f} MB)")
            count += 1
            continue
        log(f"  · {item}")
        if archive_pdf_smart(item, dest, min_bytes=3_000_000):
            count += 1
        time.sleep(3)

    for item, fname in benziger:
        dest = out / fname
        if dest.exists() and dest.stat().st_size >= 1_000_000:
            log(f"  ✓ {fname} already present ({dest.stat().st_size / 1e6:.1f} MB)")
            count += 1
            continue
        log(f"  · {item}")
        if archive_pdf_smart(item, dest, min_bytes=1_000_000):
            count += 1
        time.sleep(2)

    return count


def task_devotional(out: Path) -> int:
    count = 0
    for name, letter, author, slug in DEVOTIONAL:
        dest = out / f"{name}.pdf"
        url = f"https://www.ccel.org/ccel/{letter}/{author}/{slug}/cache/{slug}.pdf"
        if ccel_download(url, dest, min_bytes=100_000):
            count += 1
        time.sleep(1)
    return count


def main() -> int:
    print("=" * 70)
    print("CatholicCorpus Task 5 v3 — CCEL + Summa (metadata-verified)")
    print("=" * 70)

    tasks = [
        ("Ante-Nicene Fathers (10 vols)", "ante_nicene_fathers", task_anf, 10),
        ("NPNF Series 1 (14 vols)",       "npnf_series1",        task_npnf1, 14),
        ("NPNF Series 2 (14 vols)",       "npnf_series2",        task_npnf2, 14),
        ("Summa Theologica (archive.org)","summa_theologiae",    task_summa, 3),
        ("Devotional Classics",           "devotional",          task_devotional, len(DEVOTIONAL)),
    ]

    results = {}
    for name, dirname, fn, expected in tasks:
        out = BASE_DIR / dirname
        out.mkdir(exist_ok=True)
        print(f"\n=== {name} → {dirname}/ ===")
        try:
            got = fn(out)
        except Exception as e:
            log(f"  ✗ handler error: {type(e).__name__}: {e}")
            got = 0
        results[dirname] = {"got": got, "expected": expected}
        log(f"  → {got}/{expected} PDFs")

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    total_got = sum(r["got"] for r in results.values())
    total_exp = sum(r["expected"] for r in results.values())
    for k, v in results.items():
        status = "✓" if v["got"] >= v["expected"] else "⚠" if v["got"] > 0 else "✗"
        print(f"  {status} {k:25s} {v['got']:3d}/{v['expected']:3d}")
    print(f"\nTotal: {total_got}/{total_exp} PDFs")

    (BASE_DIR / "download_results.json").write_text(json.dumps(results, indent=2) + "\n")
    return 0 if total_got >= total_exp * 0.7 else 1


if __name__ == "__main__":
    sys.exit(main())
