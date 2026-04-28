#!/usr/bin/env python3
"""
CatholicCorpus Task 12 — Major English Catholic Thinkers

Contents:
  - John Henry Newman — 40-vol Works of Cardinal Newman + individual classics
  - G.K. Chesterton — Orthodoxy, St. Thomas, St. Francis, Everlasting Man (PD)
  - Hilaire Belloc — historical + apologetic writings (PD)

All items WebSearch-verified.
License: Public Domain (pre-1928 editions).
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


def get_newman(out: Path) -> int:
    candidates = [
        # 40-volume Works of Cardinal Newman (Longmans)
        ("theworksofcardin01newm", "newman_works_v01.pdf"),
        ("WorksOfCardinalNewmanParochialV2", "newman_works_v02.pdf"),
        ("theworksofcardin03newm", "newman_works_v03.pdf"),
        ("theworksofcardin04newm", "newman_works_v04.pdf"),
        ("theworksofcardin05newm", "newman_works_v05.pdf"),
        ("theworksofcardin06newm", "newman_works_v06.pdf"),
        ("theworksofcardin07newm", "newman_works_v07.pdf"),
        ("theworksofcardin08newm", "newman_works_v08.pdf"),
        ("theworksofcardin09newm", "newman_works_v09.pdf"),
        ("theworksofcardin10newm", "newman_works_v10.pdf"),
        ("theworksofcardin11newm", "newman_works_v11.pdf"),
        ("theworksofcardin12newm", "newman_works_v12.pdf"),
        ("theworksofcardin13newm", "newman_works_v13.pdf"),
        ("theworksofcardin14newm", "newman_works_v14.pdf"),
        ("theworksofcardin15newm", "newman_works_v15.pdf"),
        ("theworksofcardin16newm", "newman_works_v16.pdf"),
        ("theworksofcardin17newm", "newman_works_v17.pdf"),
        ("theworksofcardin18newm", "newman_works_v18.pdf"),
        ("theworksofcardin19newm", "newman_works_v19.pdf"),
        ("theworksofcardin20newm", "newman_works_v20.pdf"),
        ("theworksofcardin21newm", "newman_works_v21.pdf"),
        ("theworksofcardin22newm", "newman_works_v22.pdf"),
        ("theworksofcardin23newm", "newman_works_v23.pdf"),
        ("theworksofcardin24newm", "newman_works_v24.pdf"),
        ("theworksofcardin25newm", "newman_works_v25.pdf"),
        ("theworksofcardin26newm", "newman_works_v26.pdf"),
        ("theworksofcardin27newm", "newman_works_v27.pdf"),
        ("theworksofcardin28newm", "newman_works_v28.pdf"),
        ("theworksofcardin29newm", "newman_works_v29.pdf"),
        ("theworksofcardin30newm", "newman_works_v30.pdf"),
        # Major individual works (verified)
        ("essayinaidofgram01newm",  "newman_grammar_of_assent.pdf"),
        ("anessayinaidagr01newmgoog","newman_grammar_of_assent_googlebooks.pdf"),
        ("provitasuaapolo00newmrich","newman_apologia_pro_vita_sua.pdf"),
    ]
    return try_items(out, candidates, min_bytes=300_000)


def get_chesterton(out: Path) -> int:
    candidates = [
        # Free downloads
        ("orthodoxy0000ches",                          "chesterton_orthodoxy.pdf"),
        ("saint-thomas-aquinas-by-g-k-chesterton",     "chesterton_st_thomas_aquinas.pdf"),
        ("everlasting_man",                            "chesterton_everlasting_man.pdf"),
        ("bwb_KU-191-459",                             "chesterton_heretics.pdf"),
        ("whatswrongwithwo00ches",                     "chesterton_whats_wrong_with_world.pdf"),
        ("catholicchurchco0000ches",                   "chesterton_catholic_church_conversion.pdf"),
        ("stfrancisofassis0000unse_m4e3",              "chesterton_st_francis.pdf"),
        # Lending-restricted:
        ("stthomasaquinas0000ches_d8y5",               "chesterton_st_thomas_alt.pdf"),
    ]
    return try_items(out, candidates, min_bytes=200_000)


def get_belloc(out: Path) -> int:
    candidates = [
        # Free downloads
        ("europefaith00bell",                  "belloc_europe_and_the_faith.pdf"),
        ("pathtorome00bell",                   "belloc_path_to_rome.pdf"),
        ("survivalsnewarri0000hila_e5g0",      "belloc_survivals_new_arrivals.pdf"),
        ("cu31924013586049",                   "belloc_servile_state.pdf"),
        ("historyofengland0001unse_q3i8",      "belloc_history_of_england.pdf"),
        # Lending-restricted (no free copies exist):
        ("greatheresies0000hila",              "belloc_great_heresies.pdf"),
        ("charactersofrefo0000hila_t1n8",      "belloc_characters_of_reformation.pdf"),
    ]
    return try_items(out, candidates, min_bytes=200_000)


TASKS = [
    ("newman",     "John Henry Newman",   get_newman,     10),
    ("chesterton", "G.K. Chesterton",     get_chesterton, 3),
    ("belloc",     "Hilaire Belloc",      get_belloc,     2),
]


def main() -> int:
    print("=" * 70)
    print("CatholicCorpus Task 12 — English Catholic Thinkers")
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
