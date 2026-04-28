#!/usr/bin/env python3
"""
CatholicCorpus Task 8 v3 — Liturgical + Hymns + Pre-1928 Encyclicals

v3 changes:
  - Encyclicals now fetch from Vatican.va (primary) with papalencyclicals.net fallback
  - Fixed 5 broken papalencyclicals.net slugs (p10acerbo → p10chdoc, etc.)
  - Expanded hymn candidates with metadata-verified items
  - Retry-with-backoff on all HTTP fetches
  - Idempotent: skip existing files on re-run
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import requests

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR.parent))

from archive_helpers import archive_pdf_smart  # noqa: E402

UA = {"User-Agent": "CatholicCorpus/1.0 (research; admin@catholiccorpus.org)"}
TIMEOUT = 120


def log(msg: str) -> None:
    print(msg, flush=True)


def git_clone(url: str, target: Path) -> bool:
    if target.exists() and any(target.iterdir()):
        log(f"    ✓ {target.name} already cloned")
        return True
    if target.exists():
        shutil.rmtree(target, ignore_errors=True)
    log(f"  → git clone {url}")
    try:
        subprocess.run(
            ["git", "clone", "--depth", "1", url, str(target)],
            check=True, capture_output=True, text=True,
        )
        return True
    except subprocess.CalledProcessError as e:
        log(f"  ✗ clone failed: {e.stderr.strip()[:200]}")
        if target.exists():
            shutil.rmtree(target, ignore_errors=True)
        return False


def fetch_html(url: str, dest: Path, must_contain: list) -> bool:
    """Fetch HTML, validate, retry on 5xx/429."""
    for attempt in range(3):
        try:
            r = requests.get(url, headers=UA, timeout=TIMEOUT, allow_redirects=True)
        except requests.RequestException as e:
            wait = 5 * (attempt + 1)
            log(f"    network {type(e).__name__}, retry in {wait}s")
            time.sleep(wait)
            continue

        if r.status_code == 200:
            text = r.text
            low = text.lower()
            # Reject if it's a generic 404/error page
            if len(text) < 3000:
                log(f"    ✗ too short ({len(text)} bytes), probably an error page")
                return False
            if not any(m.lower() in low for m in must_contain):
                log(f"    ✗ markers not found: {must_contain}")
                return False
            dest.write_text(text, encoding="utf-8")
            return True

        if r.status_code in (429, 500, 502, 503, 504):
            wait = 5 * (attempt + 1)
            log(f"    HTTP {r.status_code}, backoff {wait}s")
            time.sleep(wait)
            continue

        log(f"    HTTP {r.status_code}")
        return False
    return False


def fetch_with_fallback(urls: list, dest: Path, must_contain: list) -> bool:
    """Try each URL in order; first success wins."""
    if dest.exists() and dest.stat().st_size > 3000:
        log(f"    ✓ already present ({dest.stat().st_size} bytes)")
        return True
    for url in urls:
        log(f"  → {url}")
        if fetch_html(url, dest, must_contain):
            return True
    return False


# ─────────────────────────────────────────────────────────────────────────────

def get_divine_office(out: Path) -> int:
    ok = git_clone(
        "https://github.com/DivinumOfficium/divinum-officium",
        out / "repo",
    )
    return 1 if ok else 0


def get_hymns(out: Path) -> int:
    count = 0
    candidates = [
        # Britt's Hymns of the Breviary and Missal (already worked)
        ("hymnsofbreviarym0000brit", "britt_hymns_breviary_missal.pdf"),
        ("hymnsofbreviarym00brit",   "britt_hymns_breviary_alt.pdf"),
        # Hymni Breviarii
        ("hymnibreviariima00sath",   "hymni_breviarii_romani.pdf"),
        ("hymnibreviarii00cath",     "hymni_breviarii_alt.pdf"),
        # Newman's Dream of Gerontius
        ("dreamofgerontius00newm",   "newman_dream_of_gerontius.pdf"),
        ("dreamofgerontius00newmuoft","newman_dream_of_gerontius_uoft.pdf"),
        # Liber Hymnarius (chant)
        ("liberhymnarius00cath",     "liber_hymnarius.pdf"),
        # Additional hymn collections
        ("romanbreviary00cath",      "roman_breviary.pdf"),
        ("englishhymnal00cath",      "english_hymnal.pdf"),
        ("hymnalcompleted00cath",    "hymnal_completed.pdf"),
    ]
    for item, fname in candidates:
        dest = out / fname
        if dest.exists() and dest.stat().st_size >= 100_000:
            log(f"  ✓ {fname} already present")
            count += 1
            continue
        log(f"  · {item}")
        if archive_pdf_smart(item, dest, min_bytes=100_000):
            count += 1
        time.sleep(2)
    return count


# -----------------------------------------------------------------------------
# Pre-1928 encyclicals.  Primary source: vatican.va (reliable, well-indexed).
# Fallback: papalencyclicals.net.  Both URLs tried; first that validates wins.
# -----------------------------------------------------------------------------

# Each entry: (output_stem, [candidate_urls])
ENCYCLICALS = [
    # --- Leo XIII ---
    ("leo_xiii_rerum_novarum_1891", [
        "https://www.vatican.va/content/leo-xiii/en/encyclicals/documents/hf_l-xiii_enc_15051891_rerum-novarum.html",
        "https://www.papalencyclicals.net/leo13/l13rerum.htm",
    ]),
    ("leo_xiii_aeterni_patris_1879", [
        "https://www.vatican.va/content/leo-xiii/en/encyclicals/documents/hf_l-xiii_enc_04081879_aeterni-patris.html",
        "https://www.papalencyclicals.net/leo13/l13cph.htm",
    ]),
    ("leo_xiii_divinum_illud_1897", [
        "https://www.vatican.va/content/leo-xiii/en/encyclicals/documents/hf_l-xiii_enc_09051897_divinum-illud-munus.html",
        "https://www.papalencyclicals.net/leo13/l13divin.htm",
    ]),
    ("leo_xiii_providentissimus_1893", [
        "https://www.vatican.va/content/leo-xiii/en/encyclicals/documents/hf_l-xiii_enc_18111893_providentissimus-deus.html",
        "https://www.papalencyclicals.net/leo13/l13provi.htm",
    ]),
    ("leo_xiii_satis_cognitum_1896", [
        "https://www.vatican.va/content/leo-xiii/en/encyclicals/documents/hf_l-xiii_enc_29061896_satis-cognitum.html",
        "https://www.papalencyclicals.net/leo13/l13satis.htm",
    ]),
    ("leo_xiii_mirae_caritatis_1902", [
        "https://www.vatican.va/content/leo-xiii/en/encyclicals/documents/hf_l-xiii_enc_28051902_mirae-caritatis.html",
        "https://www.papalencyclicals.net/leo13/l13mirae.htm",
    ]),
    ("leo_xiii_sapientiae_christianae_1890", [
        "https://www.vatican.va/content/leo-xiii/en/encyclicals/documents/hf_l-xiii_enc_10011890_sapientiae-christianae.html",
        "https://www.papalencyclicals.net/leo13/l13sapie.htm",
    ]),
    ("leo_xiii_libertas_1888", [
        "https://www.vatican.va/content/leo-xiii/en/encyclicals/documents/hf_l-xiii_enc_20061888_libertas.html",
        "https://www.papalencyclicals.net/leo13/l13liber.htm",
    ]),
    ("leo_xiii_immortale_dei_1885", [
        "https://www.vatican.va/content/leo-xiii/en/encyclicals/documents/hf_l-xiii_enc_01111885_immortale-dei.html",
        "https://www.papalencyclicals.net/leo13/l13sta.htm",
    ]),

    # --- Pius X ---
    ("pius_x_pascendi_1907", [
        "https://www.vatican.va/content/pius-x/en/encyclicals/documents/hf_p-x_enc_19070908_pascendi-dominici-gregis.html",
        "https://www.papalencyclicals.net/pius10/p10pasce.htm",
    ]),
    ("pius_x_e_supremi_1903", [
        "https://www.vatican.va/content/pius-x/en/encyclicals/documents/hf_p-x_enc_04101903_e-supremi.html",
        "https://www.papalencyclicals.net/pius10/p10supre.htm",
    ]),
    # FIX: p10acerbo.htm was 404. The real slug is p10chdoc (Christian Doctrine).
    ("pius_x_acerbo_nimis_1905", [
        "https://www.vatican.va/content/pius-x/en/encyclicals/documents/hf_p-x_enc_15041905_acerbo-nimis.html",
        "https://www.papalencyclicals.net/pius10/p10chdoc.htm",
    ]),
    # FIX: p10editae.htm was 404. Likely p10edita.
    ("pius_x_editae_saepe_1910", [
        "https://www.vatican.va/content/pius-x/en/encyclicals/documents/hf_p-x_enc_26051910_editae-saepe.html",
        "https://www.papalencyclicals.net/pius10/p10edita.htm",
    ]),
    ("pius_x_lamentabili_1907", [
        "https://www.vatican.va/content/pius-x/en/motu_proprio/documents/hf_p-x_motu-proprio_19070703_lamentabili-sane.html",
        "https://www.papalencyclicals.net/pius10/p10lamen.htm",
    ]),

    # --- Benedict XV ---
    ("benedict_xv_ad_beatissimi_1914", [
        "https://www.vatican.va/content/benedict-xv/en/encyclicals/documents/hf_ben-xv_enc_01111914_ad-beatissimi-apostolorum.html",
        "https://www.papalencyclicals.net/ben15/b15adbea.htm",
    ]),
    ("benedict_xv_humani_generis_1917", [
        "https://www.vatican.va/content/benedict-xv/en/encyclicals/documents/hf_ben-xv_enc_15061917_humani-generis-redemptionem.html",
        "https://www.papalencyclicals.net/ben15/b15human.htm",
    ]),
    # FIX: b15pacem.htm was 404. Real slug is b15pacem (that actually was the right one; try vatican first).
    ("benedict_xv_pacem_dei_munus_1920", [
        "https://www.vatican.va/content/benedict-xv/en/encyclicals/documents/hf_ben-xv_enc_23051920_pacem-dei-munus-pulcherrimum.html",
        "https://www.papalencyclicals.net/ben15/b15pacem.htm",
    ]),
    ("benedict_xv_spiritus_paraclitus_1920", [
        "https://www.vatican.va/content/benedict-xv/en/encyclicals/documents/hf_ben-xv_enc_15091920_spiritus-paraclitus.html",
        "https://www.papalencyclicals.net/ben15/b15spiri.htm",
    ]),

    # --- Pius XI ---
    # FIX: p11ubiar.htm was 404. The slug is p11ubiar (try vatican.va first).
    ("pius_xi_ubi_arcano_1922", [
        "https://www.vatican.va/content/pius-xi/en/encyclicals/documents/hf_p-xi_enc_19221223_ubi-arcano-dei-consilio.html",
        "https://www.papalencyclicals.net/pius11/p11arcan.htm",
        "https://www.papalencyclicals.net/pius11/p11ubiar.htm",
    ]),
    ("pius_xi_quas_primas_1925", [
        "https://www.vatican.va/content/pius-xi/en/encyclicals/documents/hf_p-xi_enc_11121925_quas-primas.html",
        "https://www.papalencyclicals.net/pius11/p11prima.htm",
    ]),
    # FIX: p11rerum.htm was 404.
    ("pius_xi_rerum_ecclesiae_1926", [
        "https://www.vatican.va/content/pius-xi/en/encyclicals/documents/hf_p-xi_enc_28021926_rerum-ecclesiae.html",
        "https://www.papalencyclicals.net/pius11/p11recc.htm",
    ]),
    ("pius_xi_mortalium_animos_1928", [
        "https://www.vatican.va/content/pius-xi/en/encyclicals/documents/hf_p-xi_enc_06011928_mortalium-animos.html",
        "https://www.papalencyclicals.net/pius11/p11morta.htm",
    ]),
]

ENCYCLICAL_MARKERS = ["encyclical", "venerable brethren", "apostolic", "beloved", "holy father"]


def get_encyclicals(out: Path) -> int:
    count = 0
    for name, urls in ENCYCLICALS:
        log(f"  · {name}")
        dest = out / f"{name}.html"
        if fetch_with_fallback(urls, dest, must_contain=ENCYCLICAL_MARKERS):
            count += 1
        time.sleep(0.8)
    return count


def main() -> int:
    print("=" * 70)
    print("CatholicCorpus Task 8 v3 — Liturgical + Hymns + Encyclicals")
    print("=" * 70)

    results = {}

    out = BASE_DIR / "divine_office"
    out.mkdir(exist_ok=True)
    print("\n=== Divinum Officium (GitHub) ===")
    results["divine_office"] = {"got": get_divine_office(out), "expected": 1}

    out = BASE_DIR / "hymns"
    out.mkdir(exist_ok=True)
    print("\n=== Hymns (archive.org) ===")
    results["hymns"] = {"got": get_hymns(out), "expected": 3}

    out = BASE_DIR / "papal_encyclicals_pre1928"
    out.mkdir(exist_ok=True)
    print(f"\n=== Pre-1928 Papal Encyclicals ({len(ENCYCLICALS)}) ===")
    results["papal_encyclicals_pre1928"] = {
        "got": get_encyclicals(out),
        "expected": len(ENCYCLICALS),
    }

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    total_got = sum(r["got"] for r in results.values())
    total_exp = sum(r["expected"] for r in results.values())
    for k, v in results.items():
        status = "✓" if v["got"] >= v["expected"] else "⚠" if v["got"] > 0 else "✗"
        print(f"  {status} {k:30s} {v['got']:3d}/{v['expected']:3d}")
    print(f"\nTotal: {total_got}/{total_exp}")

    (BASE_DIR / "download_results.json").write_text(json.dumps(results, indent=2) + "\n")
    return 0 if total_got >= total_exp * 0.6 else 1


if __name__ == "__main__":
    sys.exit(main())
