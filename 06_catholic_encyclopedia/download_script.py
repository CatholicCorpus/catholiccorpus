#!/usr/bin/env python3
"""
Catholic Encyclopedia Download - Task 6 (v3)

Pivot: The newadvent.org site no longer exposes a public alphabetical article
index (since ~2010 it's been a paywalled teaser). Crawling it yields nothing.

Instead, we grab the full 1913 Knights of Columbus Special Edition from
Archive.org, 15 volumes, each a single PDF. This is the definitive public-domain
scan of the original Herbermann/Pallen/Shahan/etc. encyclopedia.

Supplementary: we also grab the Herbermann 1907 edition on archive.org
(catholicencyclopNNherbuoft, volumes 01-15) as a cross-reference.

Output: 06_catholic_encyclopedia/volumes/*.pdf  (~15 files, 1-2 GB total)
Everything is validated (%PDF header + min size), resumable (skip if present),
exponential backoff on 503/429.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR.parent))

from archive_helpers import archive_pdf_smart  # noqa: E402

VOLUMES_DIR = BASE_DIR / "volumes"
VOLUMES_DIR.mkdir(exist_ok=True)


def log(msg: str) -> None:
    print(msg, flush=True)


def download_set(candidates, out_dir: Path, min_bytes: int = 10_000_000) -> int:
    """Download a list of (item, filename) pairs into out_dir."""
    count = 0
    for item, fname in candidates:
        dest = out_dir / fname
        if dest.exists() and dest.stat().st_size >= min_bytes:
            log(f"  ✓ {fname} already present ({dest.stat().st_size / 1e6:.1f} MB)")
            count += 1
            continue
        log(f"  · {item} → {fname}")
        if archive_pdf_smart(item, dest, min_bytes=min_bytes):
            log(f"    ✓ saved ({dest.stat().st_size / 1e6:.1f} MB)")
            count += 1
        else:
            log(f"    ✗ failed")
        time.sleep(3)
    return count


# Knights of Columbus Special Edition, 1913 — 15 volumes, all on archive.org
KOFC_ITEMS = [(f"V{n:02d}CatholicEncyclopediaKOfC",
               f"catholic_encyclopedia_1913_kofc_v{n:02d}.pdf")
              for n in range(1, 16)]

# Herbermann 1907 edition (cross-reference) - 15 volumes
HERBERMANN_ITEMS = [(f"catholicencyclop{n:02d}herbuoft",
                     f"catholic_encyclopedia_1907_herbermann_v{n:02d}.pdf")
                    for n in range(1, 16)]


def main() -> int:
    print("=" * 70)
    print("CatholicCorpus Task 6 v3 — 1913 Catholic Encyclopedia (15 vols)")
    print("=" * 70)

    # Try Knights of Columbus 1913 first (the complete, indexed edition)
    print("\n=== Knights of Columbus Special Edition, 1913 ===")
    kofc_count = download_set(KOFC_ITEMS, VOLUMES_DIR, min_bytes=5_000_000)

    # Fall back / supplement with Herbermann 1907 for any missing volumes
    herb_count = 0
    if kofc_count < 15:
        print("\n=== Herbermann 1907 edition (fallback / supplement) ===")
        herb_count = download_set(HERBERMANN_ITEMS, VOLUMES_DIR, min_bytes=5_000_000)

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"KofC 1913 volumes:       {kofc_count}/15")
    print(f"Herbermann 1907 volumes: {herb_count}/15")

    actual_files = sorted(VOLUMES_DIR.glob("*.pdf"))
    total_size = sum(p.stat().st_size for p in actual_files)
    print(f"Total PDFs on disk: {len(actual_files)}")
    print(f"Total size: {total_size / 1e9:.2f} GB")

    results = {
        "kofc_1913": kofc_count,
        "herbermann_1907": herb_count,
        "total_pdfs": len(actual_files),
        "total_bytes": total_size,
    }
    (BASE_DIR / "download_results.json").write_text(json.dumps(results, indent=2) + "\n")

    return 0 if len(actual_files) >= 10 else 1


if __name__ == "__main__":
    sys.exit(main())
