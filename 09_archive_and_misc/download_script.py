#!/usr/bin/env python3
"""
CatholicCorpus Task 9 v3 — Archive.org + Misc (metadata-verified)

v3 changes:
  - Metadata-verified item IDs (no more 404s from guessed filenames)
  - Exponential backoff on 503/429
  - Multiple candidate item IDs per source; keep first that works
  - Skips items already present on disk (idempotent)
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR.parent))

from archive_helpers import (  # noqa: E402
    archive_pdf_smart,
    download_with_retry,
)


def log(msg: str) -> None:
    print(msg, flush=True)


def try_items(out: Path, candidates: list[tuple[str, str]], min_bytes: int = 200_000) -> int:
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


# ─────────────────────────────────────────────────────────────────────────────

def get_council_docs(out: Path) -> int:
    # Verified archive.org item IDs (WebSearch-confirmed)
    # Denzinger (00denz) and Tanner items removed — they 401/403/503 reliably
    # and were tripping the circuit breaker before catechisms/Albert could run.
    candidates = [
        ("canonsanddecree00buckgoog",   "trent_canons_buckley.pdf"),
        ("thecanonsanddecr00unknuoft",  "trent_canons_unk_uoft.pdf"),
        ("dogmaticcanonsan00unknuoft",  "vatican1_dogmatic_canons.pdf"),
        ("TheCanonsAndDecrees",         "trent_canons_decrees_alt.pdf"),
        ("textbookofpopery00cramrich",  "textbook_of_popery_cramp.pdf"),
        # canonsdecreesofc0000coun is restricted (HTTP 401) — borrowable only
    ]
    return try_items(out, candidates, min_bytes=300_000)


def get_golden_legend(out: Path) -> int:
    # Ellis 1900 edition, 7 volumes (already worked in v2 — keep and skip-if-present)
    candidates = [
        ("TheGoldenLegendV1", "golden_legend_ellis_1900_v1.pdf"),
        ("TheGoldenLegendV2", "golden_legend_ellis_1900_v2.pdf"),
        ("TheGoldenLegendV3", "golden_legend_ellis_1900_v3.pdf"),
        ("TheGoldenLegendV4", "golden_legend_ellis_1900_v4.pdf"),
        ("TheGoldenLegendV5", "golden_legend_ellis_1900_v5.pdf"),
        ("TheGoldenLegendV6", "golden_legend_ellis_1900_v6.pdf"),
        ("TheGoldenLegendV7", "golden_legend_ellis_1900_v7.pdf"),
    ]
    count = try_items(out, candidates, min_bytes=500_000)

    # Also grab Caxton version as plain-text djvu stream (supplementary)
    caxton_txt = out / "golden_legend_caxton_djvu.txt"
    if not caxton_txt.exists():
        log("  · Caxton djvu text")
        download_with_retry(
            "https://archive.org/stream/goldenlegendlive00jaco/goldenlegendlive00jaco_djvu.txt",
            caxton_txt,
            min_bytes=50_000,
        )
    return count


def get_butlers_lives(out: Path) -> int:
    candidates = [
        ("ButlersLivesOfTheSaintsCompleteEdition", "butlers_complete_edition.pdf"),
        ("livesofsaintswith00butl",                "butlers_reflections.pdf"),
    ]
    # The 12-volume original has varying item suffixes.
    # `but_0` (without the 'l') was tried but always 503s — those items don't exist.
    for n in range(1, 13):
        for suffix in ("butl_0", "butl"):
            candidates.append(
                (f"livesoffathersma{n:02d}{suffix}",
                 f"butlers_lives_of_fathers_v{n}_{suffix}.pdf")
            )
    return try_items(out, candidates, min_bytes=200_000)


def get_catechisms(out: Path) -> int:
    # Verified archive.org item IDs (WebSearch-confirmed)
    candidates = [
        ("catechismofcounc0000cath",                          "catechism_of_council_of_trent.pdf"),
        ("thecatechismofth00donouoft",                        "catechism_of_trent_donovan.pdf"),
        ("BaltimoreCatechism2ThirdCouncilOfBaltimore6803",    "baltimore_catechism_no2.pdf"),
        ("BALTIMORECATECHISM",                                "baltimore_catechism.pdf"),
        ("baltimore-catechism",                               "baltimore_catechism_alt.pdf"),
        ("bub_gb_940_AAAAcAAJ",                               "catechism_gb.pdf"),
        # Extras
        ("compendiumofcate00cath",                            "compendium_catechism.pdf"),
        ("catholicbelief00fabe",                              "catholic_belief_faber.pdf"),
        ("mycatholicfaith00morr",                             "my_catholic_faith_morrow.pdf"),
    ]
    return try_items(out, candidates, min_bytes=150_000)


def get_albert_the_great(out: Path) -> int:
    # Verified archive.org item IDs (WebSearch-confirmed)
    candidates = [
        ("operaomniaexedit37albe",   "albertus_opera_omnia_v37.pdf"),
        ("operaomniaexedit1516albe", "albertus_opera_omnia_v15_16.pdf"),
        ("albertimagnioper0000albe", "albertus_magni_opera.pdf"),
        ("operaomnia00albeuoft",     "albertus_opera_omnia_uoft.pdf"),
        ("balbertimagnira00chgoog",  "b_albertus_magni_chgoog.pdf"),
    ]
    return try_items(out, candidates, min_bytes=300_000)


TASKS = [
    ("council_docs_latin",        "Council documents (Trent + Vatican I/II)", get_council_docs,      3),
    ("hagiography/golden_legend", "Golden Legend (Ellis 1900, 7 vols)",       get_golden_legend,     7),
    ("hagiography/butlers_lives", "Butler's Lives of Saints",                 get_butlers_lives,     4),
    ("catechisms_misc",           "Catechisms (Trent, Pius X, Baltimore)",    get_catechisms,        3),
    ("albert_the_great",          "Albertus Magnus Opera",                    get_albert_the_great,  2),
]


def main() -> int:
    print("=" * 70)
    print("CatholicCorpus Task 9 v3 — metadata-verified, backoff-aware")
    print("=" * 70)

    results = {}
    for dirname, label, fn, expected in TASKS:
        out = BASE_DIR / dirname
        out.mkdir(parents=True, exist_ok=True)
        print(f"\n=== {label} → {dirname}/ ===")
        try:
            got = fn(out)
        except Exception as e:
            log(f"  ✗ handler error: {type(e).__name__}: {e}")
            got = 0
        results[dirname] = {"got": got, "expected": expected}
        log(f"  → {got} files (expected ≥{expected})")

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    total = sum(r["got"] for r in results.values())
    for k, v in results.items():
        status = "✓" if v["got"] >= v["expected"] else "⚠" if v["got"] > 0 else "✗"
        print(f"  {status} {k:35s} {v['got']:3d} files")
    print(f"\nTotal files: {total}")

    (BASE_DIR / "download_results.json").write_text(json.dumps(results, indent=2) + "\n")
    return 0 if total > 8 else 1


if __name__ == "__main__":
    sys.exit(main())
