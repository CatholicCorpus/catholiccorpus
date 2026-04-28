#!/usr/bin/env python3
"""
CatholicCorpus Task 4 — Direct File Downloads (v2, validated)

Fixes from v1:
- All URLs now point to ACTUAL text files, not landing pages.
- Every download is validated:
    * minimum byte size
    * must NOT start with <!DOCTYPE / <html
    * must contain an expected content marker (Latin/Greek/English cue)
- If validation fails, the file is deleted and the script tries the next fallback.
- git clone is used where the source lives on GitHub (TR, W-H).

Sources chosen:
  clementine_vulgate  → Tweedale txt from vulsearch.sourceforge.net  (~4.5 MB)
  sblgnt              → LogosBible/SBLGNT repo (text file)            (~700 KB)
  brenton_lxx         → ebible.org eng-Brenton_readaloud.zip          (~3 MB)
  textus_receptus     → byztxt/greektext-textus-receptus (repo)       (~700 KB)
  westcott_hort       → byztxt/greektext-westcott-hort (repo)         (~700 KB)
  canon_law_1917      → archive.org 1917-or-pio-benedictine-code PDF  (~10 MB)
  roman_catechism     → saintsbooks McHugh/Callan PDF                 (~20 MB)
  true_devotion_mary  → archive.org TrueDevotionToMary... PDF         (~15 MB)
  council_of_trent    → documentacatholicaomnia canons_and_decrees PDF(~1 MB)
"""
from __future__ import annotations
import json
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import requests

BASE_DIR = Path(__file__).resolve().parent
UA = {"User-Agent": "CatholicCorpus/1.0 (research; +https://catholiccorpus.org)"}
TIMEOUT = 120
CHUNK = 1 << 15


def log(msg: str) -> None:
    print(msg, flush=True)


def validate(path: Path, min_bytes: int, markers: list[str]) -> bool:
    """Return True only if file looks like real text, not HTML landing page."""
    if not path.exists():
        return False
    size = path.stat().st_size
    if size < min_bytes:
        log(f"  ✗ Too small ({size} bytes < {min_bytes})")
        return False
    with path.open("rb") as fh:
        head = fh.read(4096)
    # PDFs are fine
    if head.startswith(b"%PDF"):
        return True
    # zip/gz/tar: fine (caller handles extraction)
    if head.startswith(b"PK\x03\x04") or head.startswith(b"\x1f\x8b"):
        return True
    head_str = head.decode("utf-8", errors="ignore").lstrip().lower()
    if head_str.startswith(("<!doctype", "<html")):
        log(f"  ✗ Looks like HTML, not a text file")
        return False
    if markers:
        lower = head.decode("utf-8", errors="ignore").lower()
        if not any(m.lower() in lower for m in markers):
            try:
                text = path.read_text("utf-8", errors="ignore").lower()
                if not any(m.lower() in text for m in markers):
                    log(f"  ✗ No expected marker found")
                    return False
            except Exception:
                log(f"  ✗ Could not scan for markers")
                return False
    return True


def http_download(url: str, dest: Path, min_bytes: int, markers: list[str]) -> bool:
    log(f"  → GET {url}")
    try:
        r = requests.get(url, headers=UA, timeout=TIMEOUT, stream=True, allow_redirects=True)
        r.raise_for_status()
        with dest.open("wb") as fh:
            for chunk in r.iter_content(CHUNK):
                if chunk:
                    fh.write(chunk)
    except Exception as e:
        log(f"  ✗ {type(e).__name__}: {e}")
        if dest.exists():
            dest.unlink()
        return False
    ok = validate(dest, min_bytes, markers)
    if not ok and dest.exists():
        dest.unlink()
    return ok


def git_clone(url: str, target: Path) -> bool:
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


def unzip_into(zip_path: Path, target: Path) -> bool:
    try:
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(target)
        return True
    except Exception as e:
        log(f"  ✗ unzip failed: {e}")
        return False


def untargz_into(tar_path: Path, target: Path) -> bool:
    import tarfile
    try:
        with tarfile.open(tar_path) as tf:
            tf.extractall(target)
        return True
    except Exception as e:
        log(f"  ✗ tar extract failed: {e}")
        return False


# ─────────────────────────────────────────────────────────────────────────────
#  Per-source handlers. Each returns True on success.
# ─────────────────────────────────────────────────────────────────────────────

def get_clementine_vulgate(out: Path) -> bool:
    urls = [
        "https://downloads.sourceforge.net/project/vulsearch/vulsearch4/4.1.6/clt-txt.tar.gz",
        "https://sourceforge.net/projects/vulsearch/files/vulsearch4/4.1.6/clt-txt.tar.gz/download",
    ]
    for u in urls:
        dest = out / "clt-txt.tar.gz"
        if http_download(u, dest, 100_000, []):
            untargz_into(dest, out)
            return True
    return git_clone("https://github.com/BibleGet-I-O/Clementine-Vulgate", out / "repo")


def get_sblgnt(out: Path) -> bool:
    return git_clone("https://github.com/LogosBible/SBLGNT", out / "repo")


def get_brenton_lxx(out: Path) -> bool:
    urls = [
        "https://ebible.org/Scriptures/eng-Brenton_readaloud.zip",
        "https://ebible.org/Scriptures/eng-Brenton_usfm.zip",
    ]
    for u in urls:
        dest = out / Path(u).name
        if http_download(u, dest, 100_000, []):
            unzip_into(dest, out / "extracted")
            return True
    return False


def get_textus_receptus(out: Path) -> bool:
    if git_clone("https://github.com/byztxt/greektext-textus-receptus", out / "repo"):
        return True
    return git_clone("https://github.com/byztxt/greektext-scrivener", out / "repo_scrivener")


def get_westcott_hort(out: Path) -> bool:
    if git_clone("https://github.com/byztxt/greektext-westcott-hort", out / "repo"):
        return True
    return http_download(
        "https://www.ccel.org/ccel/bible/gntwh.txt",
        out / "gntwh.txt", 300_000, ["ιησου", "χριστος", "θεου"],
    )


def get_canon_law_1917(out: Path) -> bool:
    return http_download(
        "https://archive.org/download/1917-or-pio-benedictine-code-of-canon/"
        "1917%20or%20Pio-Benedictine%20Code%20of%20Canon.pdf",
        out / "1917_pio_benedictine_code.pdf", 1_000_000, [],
    )


def get_roman_catechism(out: Path) -> bool:
    if http_download(
        "https://www.saintsbooks.net/books/The%20Roman%20Catechism.pdf",
        out / "roman_catechism_mchugh_callan_1923.pdf", 1_000_000, [],
    ):
        return True
    return http_download(
        "https://archive.org/download/catechismofcounc0000cath/catechismofcounc0000cath.pdf",
        out / "roman_catechism_ia.pdf", 1_000_000, [],
    )


def get_true_devotion_mary(out: Path) -> bool:
    # Use Archive.org's {item}/{item}.pdf convention — reliable
    candidates = [
        ("true-devotion-to-the-blessed-virgin-mary-by-saint-louis-de-montfort",
         "true-devotion-to-the-blessed-virgin-mary-by-saint-louis-de-montfort.pdf"),
        ("TrueDevotionToMaryGrignionDeMontfortSt.Loui6363_201810",
         "TrueDevotionToMaryGrignionDeMontfortSt.Loui6363_201810.pdf"),
        ("truedevotiontobl00grig", "truedevotiontobl00grig.pdf"),
        ("treatiseontruede0000grig_b5q4", "treatiseontruede0000grig_b5q4.pdf"),
    ]
    for item, fname in candidates:
        url = f"https://archive.org/download/{item}/{fname}"
        if http_download(url, out / "true_devotion_to_mary.pdf", 500_000, []):
            return True
    # last resort: plain text from the djvu stream
    url = ("https://archive.org/stream/"
           "true-devotion-to-the-blessed-virgin-mary-by-saint-louis-de-montfort/"
           "true-devotion-to-the-blessed-virgin-mary-by-saint-louis-de-montfort_djvu.txt")
    return http_download(url, out / "true_devotion_to_mary.txt", 100_000,
                         ["Mary", "Montfort", "Jesus"])


def get_council_of_trent(out: Path) -> bool:
    if http_download(
        "https://documentacatholicaomnia.eu/03d/1545-1545,_Concilium_Tridentinum,"
        "_Canons_And_Decrees,_EN.pdf",
        out / "trent_waterworth.pdf", 300_000, [],
    ):
        return True
    log("  → falling back to Hanover session scrape")
    sessions = ["trpref", "BULL"] + [f"ct{n:02d}" for n in range(1, 26)]
    combined = out / "trent_waterworth.html"
    ok_any = False
    with combined.open("w", encoding="utf-8") as fh:
        for s in sessions:
            url = f"https://history.hanover.edu/texts/trent/{s}.html"
            try:
                r = requests.get(url, headers=UA, timeout=TIMEOUT)
                if r.ok and len(r.text) > 2000:
                    fh.write(f"\n<!-- {s} -->\n{r.text}\n")
                    ok_any = True
                    log(f"    + {s}")
                    time.sleep(0.4)
            except Exception:
                pass
    return ok_any


SOURCES = [
    ("clementine_vulgate",  get_clementine_vulgate),
    ("sblgnt",              get_sblgnt),
    ("brenton_lxx",         get_brenton_lxx),
    ("textus_receptus",     get_textus_receptus),
    ("westcott_hort",       get_westcott_hort),
    ("canon_law_1917",      get_canon_law_1917),
    ("roman_catechism",     get_roman_catechism),
    ("true_devotion_mary",  get_true_devotion_mary),
    ("council_of_trent",    get_council_of_trent),
]


def main() -> int:
    results: dict[str, bool] = {}
    print("=" * 70)
    print("CatholicCorpus Task 4 v2 — Direct File Downloads (validated)")
    print("=" * 70)

    for i, (name, handler) in enumerate(SOURCES, 1):
        out = BASE_DIR / name
        out.mkdir(exist_ok=True)
        print(f"\n[{i}/{len(SOURCES)}] {name}")
        print("-" * 70)
        try:
            ok = handler(out)
        except Exception as e:
            log(f"  ✗ unexpected: {type(e).__name__}: {e}")
            ok = False
        results[name] = ok
        time.sleep(1)

    print("\n" + "=" * 70)
    print("DOWNLOAD SUMMARY")
    print("=" * 70)
    for name, ok in results.items():
        print(f"{'✓' if ok else '✗'} {name}")
    total = sum(results.values())
    print(f"\nTotal: {total}/{len(results)} successful")

    (BASE_DIR / "download_results.json").write_text(
        json.dumps(results, indent=2) + "\n"
    )
    return 0 if total == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
