#!/usr/bin/env python3
"""
CatholicCorpus Task 13 — Catholic Mystics & Devotional Classics

Contents:
  - Thérèse of Lisieux — Story of a Soul (autobiography)
  - Julian of Norwich — Revelations of Divine Love
  - Catherine of Siena — Dialogue
  - Ignatius of Loyola — Spiritual Exercises + Autobiography
  - Alphonsus Liguori — Glories of Mary
  - Anne Catherine Emmerich — Dolorous Passion + Life of Mary
  - Brother Lawrence — Practice of the Presence of God
  - Francis de Sales — Treatise on the Love of God

All items WebSearch-verified archive.org IDs.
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


def get_therese(out: Path) -> int:
    candidates = [
        # Free downloads first
        ("story-of-a-soul-by-saint-therese-of-lisieux", "therese_story_of_soul_alt.pdf"),
        ("StorySoul",                                   "therese_story_of_soul.pdf"),
        # Lending-restricted (will be auto-skipped by archive_helpers):
        ("storyofsoulaut00ther",                        "therese_story_of_soul_autobiography.pdf"),
        ("storyofsoul00sain",                           "therese_story_of_soul_saint.pdf"),
    ]
    return try_items(out, candidates, min_bytes=300_000)


def get_julian_norwich(out: Path) -> int:
    candidates = [
        # Free downloads first
        ("revelationsdivi00juligoog",      "julian_revelations_googlebooks.pdf"),
        ("xvirevelationsof00juli",         "julian_xvi_revelations.pdf"),
        # Lending-restricted:
        ("revelationsofdiv00juli",         "julian_revelations_divine_love.pdf"),
        ("comfortablewords00juli",         "julian_comfortable_words.pdf"),
    ]
    return try_items(out, candidates, min_bytes=200_000)


def get_catherine_siena(out: Path) -> int:
    candidates = [
        ("dialogueofseraph00cath",         "catherine_dialogue_seraphic.pdf"),
        ("dialogueofstcath00cath",         "catherine_dialogue_of_st_catherine.pdf"),
        ("lettersstcatheri00cath",         "catherine_letters.pdf"),
        ("lifeofsaintcathe00cath",         "catherine_life.pdf"),
    ]
    return try_items(out, candidates, min_bytes=300_000)


def get_ignatius(out: Path) -> int:
    candidates = [
        # Free downloads first
        ("a588350800loyouoft",                             "ignatius_spiritual_exercises_uoft.pdf"),
        ("the-autobiography-of-st.-ignatius-of-loyola",    "ignatius_autobiography.pdf"),
        # Lending-restricted:
        ("spiritualexercis00igna_0",                       "ignatius_spiritual_exercises_alt.pdf"),
        ("ignatiusofloyola0000igna",                       "ignatius_exercises_selected_works.pdf"),
    ]
    return try_items(out, candidates, min_bytes=200_000)


def get_alphonsus(out: Path) -> int:
    candidates = [
        ("thegloriesofmary00liguuoft",    "alphonsus_glories_of_mary.pdf"),
        ("gloriesofmary00ligu",           "alphonsus_glories_of_mary_alt.pdf"),
        ("waysalvation00ligu",            "alphonsus_way_of_salvation.pdf"),
        ("preparationford00ligu",         "alphonsus_preparation_for_death.pdf"),
        ("truespouseofjes00ligu",         "alphonsus_true_spouse_of_jesus.pdf"),
        ("practiceloveofj00ligu",         "alphonsus_practice_love_of_jesus.pdf"),
    ]
    return try_items(out, candidates, min_bytes=200_000)


def get_emmerich(out: Path) -> int:
    candidates = [
        # Free downloads (access-restricted: false)
        ("TheDolorousPassion",               "emmerich_dolorous_passion.pdf"),
        ("passionofourlord00emme",           "emmerich_passion_of_our_lord.pdf"),
        # Lending-restricted:
        ("lifeofblessedvir00emme",           "emmerich_life_of_blessed_virgin.pdf"),
        ("lifeofblessedvir0000mich",         "emmerich_life_blessed_virgin_michael.pdf"),
    ]
    return try_items(out, candidates, min_bytes=200_000)


def get_brother_lawrence(out: Path) -> int:
    candidates = [
        # Free downloads (access-restricted: false)
        ("ThePracticeOfThePresenceOfGod_201701",  "brother_lawrence_practice_presence_2017.pdf"),
        ("brotherlawrence01lawrgoog",              "brother_lawrence_googlebooks.pdf"),
        # Lending-restricted:
        ("practiceofpresen00lawr",                "brother_lawrence_practice_presence.pdf"),
        ("practiceofpresen00brot",                 "brother_lawrence_practice_with_maxims.pdf"),
    ]
    return try_items(out, candidates, min_bytes=100_000)


def get_francis_de_sales_love(out: Path) -> int:
    candidates = [
        # Free downloads (access-restricted: false)
        ("sfrancisdesalesb00farruoft",     "francis_de_sales_bishop_prince_geneva.pdf"),
        ("thespiritofstfra09184gut",       "francis_de_sales_spirit_gutenberg.pdf"),
        # Lending-restricted:
        ("stfrancisdesales0000unse_w6g1",  "francis_de_sales_treatise_love_god.pdf"),
    ]
    return try_items(out, candidates, min_bytes=200_000)


TASKS = [
    ("therese",              "Thérèse of Lisieux",      get_therese,              1),
    ("julian_norwich",       "Julian of Norwich",       get_julian_norwich,       1),
    ("catherine_siena",      "Catherine of Siena",      get_catherine_siena,      1),
    ("ignatius",             "Ignatius of Loyola",      get_ignatius,             2),
    ("alphonsus",            "Alphonsus Liguori",       get_alphonsus,            1),
    ("emmerich",             "Anne Catherine Emmerich", get_emmerich,             1),
    ("brother_lawrence",     "Brother Lawrence",        get_brother_lawrence,     1),
    ("francis_de_sales_love","Francis de Sales (love)", get_francis_de_sales_love,1),
]


def main() -> int:
    print("=" * 70)
    print("CatholicCorpus Task 13 — Mystics & Devotional Classics")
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
