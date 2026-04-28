#!/usr/bin/env python3
"""
CatholicCorpus Task 7 v3 — Latin + Franciscan (metadata-verified)

v3 changes:
  - Uses archive.org /metadata/ API to find real PDF filenames (not guessed)
  - Exponential backoff on 503/429
  - Items that don't exist per metadata API are skipped (no wasted retries)

Note: Aquinas Opera Omnia is already in ../01_git_repos/AquinasOperaOmnia.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR.parent))

from archive_helpers import archive_pdf_smart, fetch_metadata  # noqa: E402


def log(msg: str) -> None:
    print(msg, flush=True)


def try_items(out: Path, candidates: list[tuple[str, str]], min_bytes: int = 200_000) -> int:
    """
    For each (item, local_filename) in candidates, attempt archive_pdf_smart.
    Returns the count of successful downloads. Short-circuits on first HTTP failure
    of a candidate — moves on to the next. Gentle 2s pause between items.
    """
    count = 0
    for item, fname in candidates:
        log(f"  · {item}")
        dest = out / fname
        if dest.exists() and dest.stat().st_size >= min_bytes:
            log(f"    ✓ already present ({dest.stat().st_size} bytes)")
            count += 1
            continue
        if archive_pdf_smart(item, dest, min_bytes=min_bytes):
            log(f"    ✓ saved {fname} ({dest.stat().st_size} bytes)")
            count += 1
        time.sleep(2)
    return count


# ─────────────────────────────────────────────────────────────────────────────

def get_aquinas_note(out: Path) -> int:
    (out / "ALREADY_DOWNLOADED.md").write_text(
        "# Aquinas Opera Omnia\n\n"
        "Already downloaded in Task 1 at `../01_git_repos/AquinasOperaOmnia/`\n"
        "(~373 MB, complete Latin-English Opera Omnia).\n"
    )
    return 1


def get_anselm(out: Path) -> int:
    # WebSearch-verified. Removed ghost ID anselmproslogium00anseuoft (doesn't exist).
    candidates = [
        ("stanselmeproslog00anseuoft",     "anselm_proslogion_monologion.pdf"),
        ("sanselmicantuar04laemgoog",      "anselm_cur_deus_homo_latin.pdf"),
        ("complete-works-of-saint-anselm", "anselm_complete_works.pdf"),
        ("proslogiummonolo0000anse_x5k7",  "anselm_proslogium_monologium_2000.pdf"),
        ("basicwritingspro0000anse",       "anselm_basic_writings.pdf"),
        ("proslogiummonol00deangoog",      "anselm_proslogium_deane_googlebooks.pdf"),
    ]
    return try_items(out, candidates)


def get_peter_lombard(out: Path) -> int:
    # WebSearch-verified. All five originals were ghosts — replaced with real IDs.
    candidates = [
        ("petrilombardisen01pete",         "lombard_sententiae_quaracchi_v1.pdf"),
        ("libriivsententia01pete",         "lombard_libri_iv_sententiarum_v1.pdf"),
        ("petrilombardiepi00pete",         "lombard_episcopi_parisiensis.pdf"),
        ("sentencesbook1my0000pete_k7w9",  "lombard_sentences_silano_book1_en.pdf"),
        ("peterlombard0000rose",           "rosemann_peter_lombard_study.pdf"),
    ]
    return try_items(out, candidates)


def get_bonaventure(out: Path) -> int:
    # WebSearch-verified. All originals were ghosts. Real Quaracchi 10-vol set.
    candidates = [
        ("operaomnia07bona",               "bonaventure_opera_omnia_v07.pdf"),
        ("doctorisseraphic04bona",         "bonaventure_opera_omnia_v04.pdf"),
        ("doctorisseraphi00italgoog",      "bonaventure_opera_omnia_googlebooks.pdf"),
        ("operaomniasixtiv07bonauoft",     "bonaventure_opera_sixti_v07.pdf"),
        ("05636860.5.emory.edu",           "bonaventure_opera_omnia_emory.pdf"),
    ]
    return try_items(out, candidates)


def get_other_medievals(out: Path) -> int:
    # WebSearch-verified. Albert kept minimal (covered better in Task 9).
    candidates = [
        # Scotus
        ("joannisdunsscot00waddgoog",      "scotus_opera_omnia_wadding.pdf"),
        ("bioannisdunsscot01duns",         "scotus_commentaria_oxoniensia_v1.pdf"),
        ("bub_gb_cOfy0Fi5XHcC",            "scotus_opera_omnia_collegij_romani.pdf"),
        ("venioannisdunssc0005duns",       "scotus_summa_theologica_v5.pdf"),
        ("operaomni13duns",                "scotus_opera_omnia_v13.pdf"),
        # Ockham
        ("summalogicae0001will",           "ockham_summa_logicae.pdf"),
        ("ockhamsinterpret00mauruoft",     "ockham_interpretation_scotus.pdf"),
        ("JohnDunsScotusPhilosphicalWritings", "scotus_philosophical_writings_en.pdf"),
    ]
    return try_items(out, candidates)


TASKS = [
    ("aquinas_summa_latin", "Aquinas Opera Omnia (pointer)", get_aquinas_note, 1),
    ("anselm_latin",        "Anselm",                         get_anselm,        4),
    ("peter_lombard",       "Peter Lombard Sentences",        get_peter_lombard, 3),
    ("bonaventure",         "Bonaventure",                    get_bonaventure,   4),
    ("other_latin",         "Scotus/Ockham/Albert",           get_other_medievals, 3),
]


def main() -> int:
    print("=" * 70)
    print("CatholicCorpus Task 7 v3 — metadata-verified, backoff-aware")
    print("=" * 70)

    results = {}
    for dirname, label, fn, expected in TASKS:
        out = BASE_DIR / dirname
        out.mkdir(exist_ok=True)
        print(f"\n=== {label} → {dirname}/ ===")
        try:
            got = fn(out)
        except Exception as e:
            log(f"  ✗ handler error: {type(e).__name__}: {e}")
            got = 0
        results[dirname] = {"got": got, "expected": expected}
        log(f"  → {got}/{expected}")

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    total_got = sum(r["got"] for r in results.values())
    total_exp = sum(r["expected"] for r in results.values())
    for k, v in results.items():
        print(f"  {k:25s} {v['got']:3d}/{v['expected']:3d}")
    print(f"\nTotal: {total_got}/{total_exp}")

    (BASE_DIR / "download_results.json").write_text(json.dumps(results, indent=2) + "\n")
    return 0 if total_got >= total_exp * 0.5 else 1


if __name__ == "__main__":
    sys.exit(main())
