#!/usr/bin/env python3
"""
CatholicCorpus Task 16 — Patrologia Graeca (Migne Greek Fathers)

The Migne Patrologia Graeca (1857-1866) is a 161-volume compilation of the
Greek Church Fathers from the 1st century through the 15th. This is the
single largest body of Christian Greek literature in print.

Source
------
Archive.org item `patrologia-volumes` ("Patrologia Graeca PDF Volumes"),
a single-item upload containing OCR'd scans of 155 of the 161 volumes,
each available in multiple derivatives:

  NNN_text.pdf   — text PDF (preferred; ~35 MB; available for 55 vols)
  NNN.pdf        — image-container PDF (fallback; ~200 MB; 155 vols)
  NNN_djvu.txt   — plain OCR text (~3 MB; 155 vols)
  NNN.epub       — EPUB (~2 MB; 155 vols)

Volumes with no scan at all in this item: 7, 16, 75, 86, 87, 106.

Per volume we download:
  * the best available PDF (text.pdf if present, else image.pdf)
  * the djvu.txt OCR text (cheap, great for search/NLP)
  * the epub (reader-friendly)

Estimated total size: ~21 GB.

Usage
-----
  python3 download_script.py                 # all 161 volumes
  python3 download_script.py 1 20            # volumes 1..20
  python3 download_script.py 5               # volumes 1..5
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR.parent))

from archive_helpers import download_with_retry  # noqa: E402


PRIMARY_ITEM = "patrologia-volumes"

# Fallback sources for volumes absent from the primary item.
# Key: volume number. Value: (archive.org item id, filename prefix inside that item).
# The suffixes this script tries are: "{prefix}_text.pdf", "{prefix}.pdf",
# "{prefix}_djvu.txt", "{prefix}.epub". At each source the first PDF that
# downloads wins.
FALLBACK_SOURCES = {
    # In patrologia-graeca_202105 the files use unpadded bare numbers, e.g. "75.pdf".
    75:  ("patrologia-graeca_202105", "75"),
    106: ("patrologia-graeca_202105", "106"),
    # Each of these is a single-volume archive.org item; file prefix == item id.
    87:  ("patrologiae_cursus_completus_gr_vol_087_2",
          "patrologiae_cursus_completus_gr_vol_087_2"),
    7:   ("patrologiae_cursus_completus_gr_vol_007_irenaeus_tomus_unicus",
          "patrologiae_cursus_completus_gr_vol_007_irenaeus_tomus_unicus"),
}

# Volumes with no known archive.org scan. After extensive searching we
# could not locate these on archive.org — record them so we skip cleanly.
MISSING_VOLUMES = {16, 86}


def log(msg: str) -> None:
    print(msg, flush=True)


def file_url(item: str, name: str) -> str:
    return f"https://archive.org/download/{item}/{name}"


def already_have(path: Path, min_bytes: int) -> bool:
    return path.exists() and path.stat().st_size >= min_bytes


def _try_source(out: Path, n: int, item: str, src_prefix: str) -> int:
    """
    Try to download the 3 preferred derivatives (PDF, OCR txt, EPUB) from one
    archive.org item using a given filename prefix. Returns files saved (0-3).
    """
    vol_prefix = f"{n:03d}"
    saved = 0

    # --- PDF: prefer *_text.pdf, fall back to *.pdf ---
    text_pdf = out / f"PG_{vol_prefix}_text.pdf"
    image_pdf = out / f"PG_{vol_prefix}.pdf"

    if already_have(text_pdf, 1_000_000) or already_have(image_pdf, 1_000_000):
        log(f"  ✓ PDF already present")
        saved += 1
    else:
        log(f"  → trying {src_prefix}_text.pdf (in {item})")
        if download_with_retry(file_url(item, f"{src_prefix}_text.pdf"), text_pdf, min_bytes=500_000):
            log(f"    ✓ saved {text_pdf.name} ({text_pdf.stat().st_size // 1024 // 1024} MB)")
            saved += 1
        else:
            log(f"  → trying {src_prefix}.pdf (in {item})")
            if download_with_retry(file_url(item, f"{src_prefix}.pdf"), image_pdf, min_bytes=5_000_000):
                log(f"    ✓ saved {image_pdf.name} ({image_pdf.stat().st_size // 1024 // 1024} MB)")
                saved += 1
            else:
                log(f"    ✗ no PDF downloadable from {item}")

    # --- OCR text (djvu.txt — plain text, bypass format sniff with markers) ---
    djvu = out / f"PG_{vol_prefix}.txt"
    if already_have(djvu, 10_000):
        log(f"  ✓ OCR txt already present")
        saved += 1
    else:
        log(f"  → trying {src_prefix}_djvu.txt (in {item})")
        if download_with_retry(
            file_url(item, f"{src_prefix}_djvu.txt"),
            djvu,
            min_bytes=10_000,
            markers=[b"e", b"\xce\xb1"],  # latin 'e' or greek alpha
        ):
            log(f"    ✓ saved {djvu.name} ({djvu.stat().st_size // 1024} KB)")
            saved += 1
        else:
            log(f"    ✗ no OCR text from {item}")

    # --- EPUB ---
    epub = out / f"PG_{vol_prefix}.epub"
    if already_have(epub, 10_000):
        log(f"  ✓ EPUB already present")
        saved += 1
    else:
        log(f"  → trying {src_prefix}.epub (in {item})")
        if download_with_retry(file_url(item, f"{src_prefix}.epub"), epub, min_bytes=10_000):
            log(f"    ✓ saved {epub.name} ({epub.stat().st_size // 1024} KB)")
            saved += 1
        else:
            log(f"    ✗ no EPUB from {item}")

    return saved


def get_pg_volume(out: Path, n: int) -> int:
    """Download derivatives for one volume, trying primary source then fallback."""
    if n in MISSING_VOLUMES:
        log(f"  ↷ volume {n:03d} is known-missing from archive.org — skipping")
        return 0

    # Primary source: the `patrologia-volumes` item with 3-digit padded filenames.
    primary_prefix = f"{n:03d}"
    saved = _try_source(out, n, PRIMARY_ITEM, primary_prefix)

    # If we got nothing AND this volume has a known fallback, try that.
    if saved == 0 and n in FALLBACK_SOURCES:
        fb_item, fb_prefix = FALLBACK_SOURCES[n]
        log(f"  ↻ primary source had nothing for vol {n:03d} — trying fallback {fb_item}")
        saved = _try_source(out, n, fb_item, fb_prefix)

    return saved


def get_pg_volumes(out: Path, start: int = 1, end: int = 161) -> tuple[int, int]:
    """Returns (volumes_with_at_least_one_file, total_files_downloaded)."""
    volumes_ok = 0
    total_files = 0
    for n in range(start, end + 1):
        log(f"\n--- PG volume {n:03d} ---")
        before = total_files
        total_files += get_pg_volume(out, n)
        if total_files > before:
            volumes_ok += 1
        time.sleep(2)
    return volumes_ok, total_files


def main() -> int:
    print("=" * 70)
    print("CatholicCorpus Task 16 — Patrologia Graeca (161 volumes)")
    print(f"Primary source: archive.org/details/{PRIMARY_ITEM}")
    print("=" * 70)

    start, end = 1, 161
    if len(sys.argv) >= 3:
        start = int(sys.argv[1])
        end = int(sys.argv[2])
        print(f"Limiting to volumes {start}..{end}")
    elif len(sys.argv) == 2:
        end = int(sys.argv[1])
        print(f"Limiting to volumes 1..{end}")
    print()

    out = BASE_DIR / "volumes"
    out.mkdir(parents=True, exist_ok=True)

    volumes_ok, total_files = get_pg_volumes(out, start=start, end=end)

    requested = end - start + 1
    expected = sum(1 for n in range(start, end + 1) if n not in MISSING_VOLUMES)

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"  Volumes requested      : {requested}")
    print(f"  Expected to be present : {expected} (excl. known-missing)")
    print(f"  Volumes with ≥1 file   : {volumes_ok}")
    print(f"  Total files downloaded : {total_files}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
