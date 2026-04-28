#!/usr/bin/env python3
"""
CatholicCorpus Task 17 — Modern Magisterium (post-1928)

============================================================================
⚠️  REDISTRIBUTION NOTICE — PLEASE READ BEFORE RUNNING
============================================================================
This script downloads texts that are UNDER COPYRIGHT in most jurisdictions.
The primary rights-holders include:

  • Libreria Editrice Vaticana (LEV) — original Latin/Italian texts,
    many vernacular translations issued by the Holy See.
  • United States Conference of Catholic Bishops (USCCB) — the official
    English text of the Catechism of the Catholic Church (1994/1997).
  • National bishops' conferences — various official translations.

Copyright and fair-use posture of THIS project:

  • The PYTHON CODE in this repository is released under the MIT License
    and may be freely redistributed, modified, and republished.
  • The DOWNLOADED OUTPUT of this script (PDFs / HTML pulled from
    vatican.va) is NOT to be redistributed. Users who run this script
    obtain copies for personal study, research, or prayer under fair-use
    / fair-dealing principles in their own jurisdiction.
  • Do not commit the contents of `17_modern_magisterium/*/` to a public
    repository. A `.gitignore` rule should exclude this folder from any
    public corpus publication.

If you wish to redistribute any of this material, contact the copyright
holder directly (LEV, USCCB, or the relevant bishops' conference).

By running this script you acknowledge the above and accept personal
responsibility for how you use the resulting files.
============================================================================

Contents:
  - Vatican II — all 16 documents (4 constitutions, 9 decrees, 3 declarations)
  - Catechism of the Catholic Church (CCC) — 1992/1997 HTML
  - Code of Canon Law (1983) — Latin + English
  - Post-1928 Encyclicals (Pius XI through Francis)

Source: https://www.vatican.va  (official Holy See website).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

import requests

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR.parent))

UA = {"User-Agent": "CatholicCorpus/1.0 (academic; admin@catholiccorpus.org)"}
TIMEOUT = 120
CHUNK = 1 << 15


def log(msg: str) -> None:
    print(msg, flush=True)


# ---------------------------------------------------------------------------
# Interactive confirmation gate
# ---------------------------------------------------------------------------

def confirm_permission() -> bool:
    """
    Refuse to run unless the user explicitly confirms they understand the
    copyright situation and have the right to fetch these files for
    personal use.

    Allow non-interactive / scripted runs via:
      - env var:  CATHOLICCORPUS_TASK17_CONFIRMED=yes
      - CLI flag: --i-understand
    """
    import os

    if os.environ.get("CATHOLICCORPUS_TASK17_CONFIRMED", "").lower() in ("1", "yes", "true"):
        log("  [confirmed via CATHOLICCORPUS_TASK17_CONFIRMED=yes]")
        return True
    if "--i-understand" in sys.argv:
        log("  [confirmed via --i-understand flag]")
        return True

    print()
    print("  BEFORE YOU CONTINUE, please confirm each of the following:")
    print()
    print("  1. You understand these files are copyrighted by Libreria Editrice")
    print("     Vaticana and/or USCCB, and are NOT in the public domain.")
    print("  2. You are downloading them for personal study / research / prayer")
    print("     under fair use or fair dealing in your own jurisdiction.")
    print("  3. You will NOT redistribute the downloaded files (not on a website,")
    print("     not in a GitHub repo, not in a shared drive, not in a model")
    print("     training corpus that will be republished).")
    print("  4. If you need to republish any of this material, you will obtain")
    print("     written permission from the copyright holder first.")
    print()

    try:
        answer = input('  Type "I agree" to continue, anything else to abort: ').strip()
    except (EOFError, KeyboardInterrupt):
        print()
        print("  ✗ Aborted — no confirmation received.")
        return False

    if answer.lower() == "i agree":
        print("  ✓ Confirmation recorded. Proceeding with download.")
        print()
        return True

    print(f'  ✗ Got {answer!r} — aborting. No files will be downloaded.')
    return False


def download(url: str, dest: Path, min_bytes: int = 5_000) -> bool:
    """Download a single URL with one retry. Returns True on success."""
    if dest.exists() and dest.stat().st_size >= min_bytes:
        log(f"    ✓ already present ({dest.stat().st_size} bytes)")
        return True

    for attempt in range(2):
        try:
            with requests.get(url, headers=UA, timeout=TIMEOUT, stream=True) as r:
                if r.status_code != 200:
                    log(f"    ! HTTP {r.status_code} for {url}")
                    if attempt == 0:
                        time.sleep(3)
                        continue
                    return False
                tmp = dest.with_suffix(dest.suffix + ".part")
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(CHUNK):
                        if chunk:
                            f.write(chunk)
                if tmp.stat().st_size < min_bytes:
                    log(f"    ! too small ({tmp.stat().st_size} bytes)")
                    tmp.unlink(missing_ok=True)
                    return False
                tmp.rename(dest)
                log(f"    ✓ saved {dest.name} ({dest.stat().st_size} bytes)")
                return True
        except requests.RequestException as e:
            log(f"    ! {type(e).__name__}: {e}")
            if attempt == 0:
                time.sleep(3)
                continue
            return False
    return False


def write_sidecar(dest: Path, url: str, copyright_holder: str, note: str) -> None:
    """Record provenance + copyright info for this file."""
    sidecar = dest.with_suffix(dest.suffix + ".source.json")
    sidecar.write_text(json.dumps({
        "source_url": url,
        "source_host": urlparse(url).netloc,
        "copyright_holder": copyright_holder,
        "license_status": "COPYRIGHTED — personal use only; do not redistribute",
        "redistribution_restriction": (
            "This file is NOT to be published or redistributed. "
            "The CatholicCorpus project publishes the download CODE only."
        ),
        "note": note,
        "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }, indent=2))


def fetch_items(out: Path, items, copyright_holder: str, note: str,
                min_bytes: int = 5_000) -> int:
    count = 0
    for url, fname in items:
        log(f"  · {fname}")
        dest = out / fname
        if download(url, dest, min_bytes=min_bytes):
            write_sidecar(dest, url, copyright_holder, note)
            count += 1
        time.sleep(1)
    return count


# ---------------------------------------------------------------------------
# Vatican II (1962-1965) — 16 documents
# ---------------------------------------------------------------------------

def get_vatican_ii(out: Path) -> int:
    base = "https://www.vatican.va/archive/hist_councils/ii_vatican_council/documents"
    items = [
        # 4 Constitutions
        (f"{base}/vat-ii_const_19631204_sacrosanctum-concilium_en.html",
         "vatican_ii_sacrosanctum_concilium.html"),
        (f"{base}/vat-ii_const_19641121_lumen-gentium_en.html",
         "vatican_ii_lumen_gentium.html"),
        (f"{base}/vat-ii_const_19651118_dei-verbum_en.html",
         "vatican_ii_dei_verbum.html"),
        (f"{base}/vat-ii_const_19651207_gaudium-et-spes_en.html",
         "vatican_ii_gaudium_et_spes.html"),
        # 9 Decrees
        (f"{base}/vat-ii_decree_19631204_inter-mirifica_en.html",
         "vatican_ii_inter_mirifica.html"),
        (f"{base}/vat-ii_decree_19641121_orientalium-ecclesiarum_en.html",
         "vatican_ii_orientalium_ecclesiarum.html"),
        (f"{base}/vat-ii_decree_19641121_unitatis-redintegratio_en.html",
         "vatican_ii_unitatis_redintegratio.html"),
        (f"{base}/vat-ii_decree_19651028_christus-dominus_en.html",
         "vatican_ii_christus_dominus.html"),
        (f"{base}/vat-ii_decree_19651028_perfectae-caritatis_en.html",
         "vatican_ii_perfectae_caritatis.html"),
        (f"{base}/vat-ii_decree_19651028_optatam-totius_en.html",
         "vatican_ii_optatam_totius.html"),
        (f"{base}/vat-ii_decree_19651118_apostolicam-actuositatem_en.html",
         "vatican_ii_apostolicam_actuositatem.html"),
        (f"{base}/vat-ii_decree_19651207_presbyterorum-ordinis_en.html",
         "vatican_ii_presbyterorum_ordinis.html"),
        (f"{base}/vat-ii_decree_19651207_ad-gentes_en.html",
         "vatican_ii_ad_gentes.html"),
        # 3 Declarations
        (f"{base}/vat-ii_decl_19651028_gravissimum-educationis_en.html",
         "vatican_ii_gravissimum_educationis.html"),
        (f"{base}/vat-ii_decl_19651028_nostra-aetate_en.html",
         "vatican_ii_nostra_aetate.html"),
        (f"{base}/vat-ii_decl_19651207_dignitatis-humanae_en.html",
         "vatican_ii_dignitatis_humanae.html"),
    ]
    return fetch_items(
        out, items,
        copyright_holder="Libreria Editrice Vaticana",
        note="Vatican II (1962-1965) — official English translation from vatican.va",
        min_bytes=10_000,
    )


# ---------------------------------------------------------------------------
# Catechism of the Catholic Church (1992, revised 1997)
# ---------------------------------------------------------------------------

def get_catechism(out: Path) -> int:
    base = "https://www.vatican.va/archive/ENG0015"
    # The CCC is served as an HTML table of contents + per-section pages.
    # We grab the top-level index and the four "Parts" as a minimum.
    items = [
        (f"{base}/_INDEX.HTM",        "ccc_index.html"),
        (f"{base}/__P1.HTM",          "ccc_front_matter.html"),
        # Four Parts of the CCC
        (f"{base}/__PS.HTM",          "ccc_part_list.html"),
    ]
    # Additionally, the full prayer (Pater Noster section, creed, sacraments)
    # is split across hundreds of small HTML files. For a complete mirror the
    # user should run `wget -r` against the base URL. We stop at the index.
    count = fetch_items(
        out, items,
        copyright_holder="Libreria Editrice Vaticana / USCCB (English)",
        note=(
            "Catechism of the Catholic Church (1992/1997). "
            "For a complete section-by-section mirror, run: "
            "wget -r -np -nd -A '*.HTM' https://www.vatican.va/archive/ENG0015/"
        ),
        min_bytes=1_000,
    )

    # Also try the PDF edition if available through the Vatican archive
    pdf_candidates = [
        ("https://www.vatican.va/archive/compendium_ccc/documents/"
         "archive_2005_compendium-ccc_en.html",
         "ccc_compendium_2005.html"),
    ]
    count += fetch_items(
        out, pdf_candidates,
        copyright_holder="Libreria Editrice Vaticana",
        note="Compendium of the Catechism (2005) — shorter Q&A version",
        min_bytes=5_000,
    )
    return count


# ---------------------------------------------------------------------------
# Code of Canon Law (1983)
# ---------------------------------------------------------------------------

def get_canon_law(out: Path) -> int:
    # Note: Vatican restructured paths — English/Latin index pages now live at the
    # root of /archive/cod-iuris-canonici/, while book-level pages stay under /eng/documents/.
    archive_root = "https://www.vatican.va/archive/cod-iuris-canonici"
    base_en = f"{archive_root}/eng/documents"
    items = [
        (f"{archive_root}/cic_index_en.html",    "cic_1983_index_en.html"),
        (f"{base_en}/cic_lib1-cann1-6_en.html",  "cic_1983_book1_preliminary_en.html"),
        (f"{archive_root}/cic_index_la.html",    "cic_1983_index_lat.html"),
    ]
    return fetch_items(
        out, items,
        copyright_holder="Libreria Editrice Vaticana",
        note=(
            "Code of Canon Law (1983). "
            "For a complete mirror, run: "
            "wget -r -np -nd -A '*.html' https://www.vatican.va/archive/cod-iuris-canonici/"
        ),
        min_bytes=2_000,
    )


# ---------------------------------------------------------------------------
# Post-1928 Encyclicals — Pius XI through Francis
# ---------------------------------------------------------------------------

def get_encyclicals(out: Path) -> int:
    """
    Representative encyclicals per pope (not exhaustive — adjust list as needed).
    For a complete mirror of a single pope's corpus use e.g.:
       wget -r -np -A '*_en.html' https://www.vatican.va/content/pius-xi/en/encyclicals.html
    """
    items = [
        # Pius XI (1922-1939)
        ("https://www.vatican.va/content/pius-xi/en/encyclicals/documents/hf_p-xi_enc_19301231_casti-connubii.html",
         "pius_xi_casti_connubii_1930.html"),
        ("https://www.vatican.va/content/pius-xi/en/encyclicals/documents/hf_p-xi_enc_19310515_quadragesimo-anno.html",
         "pius_xi_quadragesimo_anno_1931.html"),
        ("https://www.vatican.va/content/pius-xi/en/encyclicals/documents/hf_p-xi_enc_14031937_mit-brennender-sorge.html",
         "pius_xi_mit_brennender_sorge_1937.html"),
        ("https://www.vatican.va/content/pius-xi/en/encyclicals/documents/hf_p-xi_enc_19370319_divini-redemptoris.html",
         "pius_xi_divini_redemptoris_1937.html"),
        # Pius XII (1939-1958)
        ("https://www.vatican.va/content/pius-xii/en/encyclicals/documents/hf_p-xii_enc_20101939_summi-pontificatus.html",
         "pius_xii_summi_pontificatus_1939.html"),
        ("https://www.vatican.va/content/pius-xii/en/encyclicals/documents/hf_p-xii_enc_29061943_mystici-corporis-christi.html",
         "pius_xii_mystici_corporis_1943.html"),
        ("https://www.vatican.va/content/pius-xii/en/encyclicals/documents/hf_p-xii_enc_30091943_divino-afflante-spiritu.html",
         "pius_xii_divino_afflante_spiritu_1943.html"),
        ("https://www.vatican.va/content/pius-xii/en/encyclicals/documents/hf_p-xii_enc_12081950_humani-generis.html",
         "pius_xii_humani_generis_1950.html"),
        # John XXIII (1958-1963)
        ("https://www.vatican.va/content/john-xxiii/en/encyclicals/documents/hf_j-xxiii_enc_15051961_mater.html",
         "john_xxiii_mater_et_magistra_1961.html"),
        ("https://www.vatican.va/content/john-xxiii/en/encyclicals/documents/hf_j-xxiii_enc_11041963_pacem.html",
         "john_xxiii_pacem_in_terris_1963.html"),
        # Paul VI (1963-1978)
        ("https://www.vatican.va/content/paul-vi/en/encyclicals/documents/hf_p-vi_enc_06081964_ecclesiam.html",
         "paul_vi_ecclesiam_suam_1964.html"),
        ("https://www.vatican.va/content/paul-vi/en/encyclicals/documents/hf_p-vi_enc_26031967_populorum.html",
         "paul_vi_populorum_progressio_1967.html"),
        ("https://www.vatican.va/content/paul-vi/en/encyclicals/documents/hf_p-vi_enc_25071968_humanae-vitae.html",
         "paul_vi_humanae_vitae_1968.html"),
        # John Paul II (1978-2005)
        ("https://www.vatican.va/content/john-paul-ii/en/encyclicals/documents/hf_jp-ii_enc_04031979_redemptor-hominis.html",
         "jpii_redemptor_hominis_1979.html"),
        ("https://www.vatican.va/content/john-paul-ii/en/encyclicals/documents/hf_jp-ii_enc_30111980_dives-in-misericordia.html",
         "jpii_dives_in_misericordia_1980.html"),
        ("https://www.vatican.va/content/john-paul-ii/en/encyclicals/documents/hf_jp-ii_enc_14091981_laborem-exercens.html",
         "jpii_laborem_exercens_1981.html"),
        ("https://www.vatican.va/content/john-paul-ii/en/encyclicals/documents/hf_jp-ii_enc_18051986_dominum-et-vivificantem.html",
         "jpii_dominum_et_vivificantem_1986.html"),
        ("https://www.vatican.va/content/john-paul-ii/en/encyclicals/documents/hf_jp-ii_enc_30121987_sollicitudo-rei-socialis.html",
         "jpii_sollicitudo_rei_socialis_1987.html"),
        ("https://www.vatican.va/content/john-paul-ii/en/encyclicals/documents/hf_jp-ii_enc_07121990_redemptoris-missio.html",
         "jpii_redemptoris_missio_1990.html"),
        ("https://www.vatican.va/content/john-paul-ii/en/encyclicals/documents/hf_jp-ii_enc_01051991_centesimus-annus.html",
         "jpii_centesimus_annus_1991.html"),
        ("https://www.vatican.va/content/john-paul-ii/en/encyclicals/documents/hf_jp-ii_enc_06081993_veritatis-splendor.html",
         "jpii_veritatis_splendor_1993.html"),
        ("https://www.vatican.va/content/john-paul-ii/en/encyclicals/documents/hf_jp-ii_enc_25031995_evangelium-vitae.html",
         "jpii_evangelium_vitae_1995.html"),
        ("https://www.vatican.va/content/john-paul-ii/en/encyclicals/documents/hf_jp-ii_enc_25051995_ut-unum-sint.html",
         "jpii_ut_unum_sint_1995.html"),
        ("https://www.vatican.va/content/john-paul-ii/en/encyclicals/documents/hf_jp-ii_enc_14091998_fides-et-ratio.html",
         "jpii_fides_et_ratio_1998.html"),
        ("https://www.vatican.va/content/john-paul-ii/en/encyclicals/documents/hf_jp-ii_enc_20030417_eccl-de-euch.html",
         "jpii_ecclesia_de_eucharistia_2003.html"),
        # Benedict XVI (2005-2013)
        ("https://www.vatican.va/content/benedict-xvi/en/encyclicals/documents/hf_ben-xvi_enc_20051225_deus-caritas-est.html",
         "benedict_xvi_deus_caritas_est_2005.html"),
        ("https://www.vatican.va/content/benedict-xvi/en/encyclicals/documents/hf_ben-xvi_enc_20071130_spe-salvi.html",
         "benedict_xvi_spe_salvi_2007.html"),
        ("https://www.vatican.va/content/benedict-xvi/en/encyclicals/documents/hf_ben-xvi_enc_20090629_caritas-in-veritate.html",
         "benedict_xvi_caritas_in_veritate_2009.html"),
        # Francis (2013-)
        ("https://www.vatican.va/content/francesco/en/encyclicals/documents/papa-francesco_20130629_enciclica-lumen-fidei.html",
         "francis_lumen_fidei_2013.html"),
        ("https://www.vatican.va/content/francesco/en/encyclicals/documents/papa-francesco_20150524_enciclica-laudato-si.html",
         "francis_laudato_si_2015.html"),
        ("https://www.vatican.va/content/francesco/en/encyclicals/documents/papa-francesco_20201003_enciclica-fratelli-tutti.html",
         "francis_fratelli_tutti_2020.html"),
    ]
    return fetch_items(
        out, items,
        copyright_holder="Libreria Editrice Vaticana",
        note="Papal encyclical — official English translation from vatican.va",
        min_bytes=5_000,
    )


TASKS = [
    ("vatican_ii",            "Vatican II (16 documents)",       get_vatican_ii,   14),
    ("catechism_1992",        "Catechism of the Catholic Church",get_catechism,     2),
    ("code_canon_law_1983",   "Code of Canon Law (1983)",        get_canon_law,     2),
    ("encyclicals_post1928",  "Encyclicals (Pius XI - Francis)", get_encyclicals,  20),
]


def main() -> int:
    print("=" * 70)
    print("CatholicCorpus Task 17 — Modern Magisterium (post-1928)")
    print("=" * 70)
    print()
    print("⚠️  REDISTRIBUTION NOTICE")
    print("   Files downloaded by this script are COPYRIGHTED by Libreria")
    print("   Editrice Vaticana and/or USCCB. Personal use only.")
    print("   Do NOT commit the contents of 17_modern_magisterium/ to a")
    print("   public repository. The CODE (this script) may be republished")
    print("   under MIT; the OUTPUT may not.")

    if not confirm_permission():
        return 1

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
    print()
    print("Reminder: do not redistribute the downloaded files.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
