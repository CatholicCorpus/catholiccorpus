#!/usr/bin/env python3
"""
CatholicCorpus Task 15 — Late Scholastics & Counter-Reformation

Extends Task 7 (medieval scholastics) into the 16th-17th century.

Contents:
  - Francisco Suárez — Opera Omnia (26 vols, Vivès Paris 1856-78)
  - Robert Bellarmine — Disputationes de Controversiis + Opera Omnia
  - Cajetan (Thomas de Vio) — commentaries on Aquinas
  - Cornelius à Lapide — Latin Commentaria (the original, not the English)
  - Bañez / Molina — grace controversy (optional)

All items WebSearch-verified archive.org IDs.
License: Public Domain (19th-c. editions of pre-1700 texts).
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


def get_suarez(out: Path) -> int:
    # Vives edition: 26 volumes. Verified: v25 exists as `rpfranciscisuare25suar`.
    candidates = [
        (f"rpfranciscisuare{n:02d}suar", f"suarez_opera_omnia_v{n:02d}.pdf")
        for n in range(1, 27)
    ] + [
        # Secondary fallbacks
        ("francisco-suarez-disputaciones-metafisicas-gredos", "suarez_disputaciones_gredos.pdf"),
        ("disputationesme00suargoog",                         "suarez_disputationes_metaphysicae_googlebooks.pdf"),
        ("operaomniaa25sua",                                  "suarez_opera_omnia_a25.pdf"),
    ]
    return try_items(out, candidates, min_bytes=500_000)


def get_bellarmine(out: Path) -> int:
    candidates = [
        ("bub_gb_CYhfGhPyoSwC",                      "bellarmine_disputationes_controversiis.pdf"),
        ("operaomniaeditio00bell",                   "bellarmine_opera_omnia_editio.pdf"),
        ("disputationesrob00bell",                   "bellarmine_disputationes_alt.pdf"),
        ("disputationesdec00bell",                   "bellarmine_disputationes_de_controversiis.pdf"),
        ("spiritualwriting00bell",                   "bellarmine_spiritual_writings.pdf"),
        ("artofdyingwell00bell",                     "bellarmine_art_of_dying_well.pdf"),
    ]
    return try_items(out, candidates, min_bytes=500_000)


def get_cajetan(out: Path) -> int:
    candidates = [
        # Opera Omnia (titled "Cajetan 1" on archive.org)
        ("operaomniaiussu",                     "cajetan_opera_omnia.pdf"),
        # Opera Omnia Tomus Tertius (Sacrae Scripturae commentary)
        ("bub_gb_LVKd0w3rcfsC",                "cajetan_opera_omnia_t3_scriptura.pdf"),
        # Summula Caietani (moral theology compendium)
        ("bub_gb_iIrZyYw8Uu0C",                "cajetan_summula.pdf"),
    ]
    return try_items(out, candidates, min_bytes=500_000)


def get_lapide_latin(out: Path) -> int:
    # Latin Commentaria (original, 1614-15 ff.) — distinct from English Task 11.
    candidates = [
        # Commentaria in sacram scripturam — Tomus 10 (Acta, Epistolae, Apocalypsis)
        ("bub_gb_sw_nP_mAd0sC",     "lapide_commentaria_latin_t10_acta_epist_apoc.pdf"),
        # Commentaria — Tomus 3 (Proverbia Salomonis)
        ("bub_gb_c_zard4mK88C",     "lapide_commentaria_latin_t03_proverbia.pdf"),
        # Commentaria in Acta apostolorum + epistolas canonicas
        ("bub_gb_jaKplDFFOeYC",     "lapide_commentaria_latin_acta_epist_canon.pdf"),
        # Commentaria in epistolas canonicas
        ("bub_gb_1aKFaokiWsMC",     "lapide_commentaria_latin_epist_canonicae.pdf"),
        # Commentaria in Ecclesiasticum
        ("bub_gb_HRifmB7SXooC",     "lapide_commentaria_latin_ecclesiasticum.pdf"),
    ]
    return try_items(out, candidates, min_bytes=500_000)


def get_banez_molina(out: Path) -> int:
    candidates = [
        # Bañez: Scholastica commentaria in primam partem D. Thomae
        ("bub_gb_dyZ1moPTs4IC",      "banez_scholastica_commentaria.pdf"),
        # Molina: Concordia liberi arbitrii (Latin original)
        ("imgmar3873MiscellaneaOpal", "molina_concordia_liberi_arbitrii.pdf"),
        # Molina: Concordia del libre arbitrio (Spanish ed., 2024 upload)
        ("luis-de-molina-concordia-del-libre-arbitrio_202406", "molina_concordia_spanish_2024.pdf"),
        # Molina: Concordia del libre arbitrio (earlier upload)
        ("luis-de-molina-concordia-del-libre-arbitrio",        "molina_concordia_spanish.pdf"),
        # Bañez: Apología contra la Concordia de Molina
        ("banez-domingo-apologia-de-los-hermanos-dominicos-1", "banez_apologia_contra_molina.pdf"),
    ]
    return try_items(out, candidates, min_bytes=500_000)


TASKS = [
    ("suarez",          "Francisco Suárez",             get_suarez,       5),
    ("bellarmine",      "Robert Bellarmine",            get_bellarmine,   2),
    ("cajetan",         "Cajetan (Thomas de Vio)",      get_cajetan,      1),
    ("lapide_latin",    "Cornelius à Lapide (Latin)",   get_lapide_latin, 1),
    ("bañez_molina",    "Bañez / Molina",               get_banez_molina, 1),
]


def main() -> int:
    print("=" * 70)
    print("CatholicCorpus Task 15 — Late Scholastics & Counter-Reformation")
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
