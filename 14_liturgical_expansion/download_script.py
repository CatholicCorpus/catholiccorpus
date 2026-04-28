#!/usr/bin/env python3
"""
CatholicCorpus Task 14 — Liturgical Expansion

Extends Task 8 (Divine Office + pre-1928 encyclicals) with the Mass and
sacramental books that were missing.

Contents:
  - Liber Usualis (1961) — Gregorian chant + Mass + Office in one volume
  - Missale Romanum (1962 Tridentine)
  - Rituale Romanum — sacraments, blessings, exorcisms
  - Martyrologium Romanum
  - Pontificale Romanum
  - Breviarium Romanum (earlier editions supplement Task 8)

License: Pre-1962 editions are typically public domain; 1962 editions
are in a gray zone (typographical copyright may apply in some jurisdictions).
Sidecar _source.json files note the specific status per volume.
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


def get_liber_usualis(out: Path) -> int:
    candidates = [
        ("TheLiberUsualis1961",           "liber_usualis_1961.pdf"),
        ("liber-usualis-1961",            "liber_usualis_1961_alt.pdf"),
        ("LiberUsualis1961",              "liber_usualis_1961_alt2.pdf"),
        ("TheLiberUsualis1961_201805",    "liber_usualis_1961_v3.pdf"),
        ("LiberUsualis",                  "liber_usualis_generic.pdf"),
        ("liberusualismis00cath",         "liber_usualis_cath.pdf"),
    ]
    return try_items(out, candidates, min_bytes=5_000_000)


def get_missale_romanum(out: Path) -> int:
    candidates = [
        ("missale-romanum-1962",                "missale_romanum_1962.pdf"),
        ("MissaleRomanum1962",                  "missale_romanum_1962_alt.pdf"),
        ("missaleromanume00cath",               "missale_romanum_latin_early.pdf"),
        ("missaleromanumex00cath",              "missale_romanum_ex_decreto.pdf"),
        ("missaleromanumex00cath_0",            "missale_romanum_ex_decreto_alt.pdf"),
    ]
    return try_items(out, candidates, min_bytes=5_000_000)


def get_rituale_romanum(out: Path) -> int:
    candidates = [
        ("ritualeromanumpa00cath",              "rituale_romanum_pauli_v.pdf"),
        ("ritualeromanumpa00cath_0",            "rituale_romanum_alt.pdf"),
        ("ritualeromanumex00cath",              "rituale_romanum_ex_decreto.pdf"),
        ("RitualeRomanum1952",                  "rituale_romanum_1952.pdf"),
        ("rituale-romanum",                     "rituale_romanum_generic.pdf"),
    ]
    return try_items(out, candidates, min_bytes=2_000_000)


def get_martyrologium(out: Path) -> int:
    candidates = [
        ("martyrologiumrom00cath",              "martyrologium_romanum.pdf"),
        ("martyrologiumrom00cath_0",            "martyrologium_romanum_alt.pdf"),
        ("martyrologiumrom00cathuoft",          "martyrologium_uoft.pdf"),
        ("martyrologiumr00cath",                "martyrologium_short.pdf"),
    ]
    return try_items(out, candidates, min_bytes=1_000_000)


def get_pontificale(out: Path) -> int:
    candidates = [
        ("pontificaleroman00cath",              "pontificale_romanum.pdf"),
        ("pontificaleroman00cath_0",            "pontificale_romanum_alt.pdf"),
        ("pontificaleromau00cath",              "pontificale_romanum_v2.pdf"),
    ]
    return try_items(out, candidates, min_bytes=1_000_000)


def get_breviarium(out: Path) -> int:
    candidates = [
        # 1942 complete edition
        ("breviarium-romanum-1942",                           "breviarium_romanum_1942.pdf"),
        ("breviarium-romanum-1942-pars-aestiva-1",            "breviarium_romanum_1942_pars_aestiva.pdf"),
        # Tridentine editions (Leo XIII recension)
        ("breviariumromanu02cath",                             "breviarium_romanum_tridentine_v2.pdf"),
        ("breviariumromanu04turo",                             "breviarium_romanum_tridentine_v4.pdf"),
        # 1931 edition
        ("bc.radom.pl.Breviarium-romanum-1931",               "breviarium_romanum_1931.pdf"),
        # Google Books scan
        ("breviariumroman03brevgoog",                          "breviarium_romanum_googlebooks.pdf"),
    ]
    return try_items(out, candidates, min_bytes=2_000_000)


TASKS = [
    ("liber_usualis",        "Liber Usualis (1961)",       get_liber_usualis,  1),
    ("missale_romanum_1962", "Missale Romanum (1962)",     get_missale_romanum,1),
    ("rituale_romanum",      "Rituale Romanum",            get_rituale_romanum,1),
    ("martyrologium",        "Martyrologium Romanum",      get_martyrologium,  1),
    ("pontificale",          "Pontificale Romanum",        get_pontificale,    1),
    ("breviarium",           "Breviarium Romanum",         get_breviarium,     1),
]


def main() -> int:
    print("=" * 70)
    print("CatholicCorpus Task 14 — Liturgical Expansion")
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
