#!/usr/bin/env python3
"""
Corpus Corporum (mlat.uzh.ch) — Bulk Downloader for CatholicCorpus Project
============================================================================

This script downloads Latin TEI XML texts from the Corpus Corporum project
at the University of Zurich. It uses the site's internal navigation and
download PHP endpoints, reverse-engineered from the open-source frontend code.

IMPORTANT: This is for NON-COMMERCIAL research use only, per Corpus Corporum's
terms. Please be respectful of the server — the script includes rate limiting.

Usage:
    python download_script.py                    # Download all collections
    python download_script.py --collection PL    # Download Patrologia Latina only
    python download_script.py --list             # List available collections
    python download_script.py --resume           # Resume interrupted download

Requirements:
    pip install requests lxml

Author: CatholicCorpus.org project
Date: 2026-03-31
"""

import os
import sys
import json
import time
import argparse
import hashlib
import logging
from pathlib import Path
from datetime import datetime

try:
    import requests
    from lxml import etree
except ImportError:
    print("Required packages not installed. Run:")
    print("  pip install requests lxml")
    sys.exit(1)

# =============================================================================
# Configuration
# =============================================================================

BASE_URL = "https://mlat.uzh.ch"
NAVIGATE_URL = f"{BASE_URL}/php_modules/navigate.php"
DOWNLOAD_URL = f"{BASE_URL}/php_modules/download.php"
BASEX_URL = f"{BASE_URL}/basex"

# Output directory (relative to this script)
OUTPUT_DIR = Path(__file__).parent

# Rate limiting: seconds between requests
DELAY_BETWEEN_REQUESTS = 1.5  # Be respectful of the server
DELAY_BETWEEN_DOWNLOADS = 2.0  # Slightly longer for actual file downloads

# Known top-level collection paths (from site navigation)
# These are the path identifiers used in the navigate.php endpoint.
# The site organizes texts hierarchically: Collection -> Author -> Work -> Text
# Keys are the site's numeric corpus idnos (from navigate.php?load=<idno>).
# Discovered 2026-04-15 by probing the root navigation endpoint.
KNOWN_COLLECTIONS = {
    "38": {
        "name": "Patrologia Latina (Migne)",
        "description": "221 volumes of Latin Church Fathers, ~85M words",
        "priority": 1,
    },
    "17098": {
        "name": "Libri sacri",
        "description": "Sacred books (Vulgate etc.), ~2.4M words",
        "priority": 2,
    },
    "11975": {
        "name": "Thomas Aquinas",
        "description": "Corpus Thomisticum, ~8.1M words (accessibility varies)",
        "priority": 3,
    },
    "12130": {
        "name": "Auctores scientiarum varii",
        "description": "Various scientific authors, ~7.3M words",
        "priority": 4,
    },
    "35": {
        "name": "Latinitas antiqua",
        "description": "Classical Latin authors",
        "priority": 5,
    },
}

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(OUTPUT_DIR / 'download.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# XML namespaces used by Corpus Corporum
CC_NS = "http://mlat.uzh.ch/2.0"
TEI_NS = "http://www.tei-c.org/ns/1.0"
NSMAP = {
    "cc": CC_NS,
    "tei": TEI_NS,
}


# =============================================================================
# State management (for resume support)
# =============================================================================

STATE_FILE = OUTPUT_DIR / ".download_state.json"


def load_state():
    """Load download state for resume capability."""
    if STATE_FILE.exists():
        with open(STATE_FILE, 'r') as f:
            return json.load(f)
    return {"downloaded": [], "failed": [], "last_collection": None, "last_path": None}


def save_state(state):
    """Save download state."""
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f, indent=2)


# =============================================================================
# HTTP Session
# =============================================================================

def create_session():
    """Create a requests session with appropriate headers."""
    session = requests.Session()
    session.headers.update({
        "User-Agent": "CatholicCorpus-Downloader/1.0 (non-commercial research; contact@catholiccorpus.org)",
        "Accept": "application/xml, text/xml, text/html, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": BASE_URL,
    })
    return session


# =============================================================================
# Navigation: Discover collections, authors, works, and texts
# =============================================================================

def navigate(session, path="/"):
    """
    Navigate the Corpus Corporum collection tree.

    The navigate.php endpoint takes a single `load` parameter which is
    a numeric idno (corpus, author, or work). With no idno (or the sentinel
    "/"), it returns the root listing of corpora.

    Hierarchy at each level:
      root           -> <contents><corpus>...</contents>
      corpus idno    -> <contents><author>... (or <corpus>/<work>)</contents>
      author idno    -> <contents><work>...</contents>
      work idno      -> <contents><text>...</contents>   (downloadable)
    """
    try:
        params = {}
        if path and path != "/":
            # Strip any leading slash — the API wants a bare idno
            params["load"] = path.lstrip("/")
        resp = session.get(NAVIGATE_URL, params=params, timeout=30)
        resp.raise_for_status()
        time.sleep(DELAY_BETWEEN_REQUESTS)
        root = etree.fromstring(resp.content)
        return root
    except requests.RequestException as e:
        logger.error(f"Navigation failed for path '{path}': {e}")
        return None
    except etree.XMLSyntaxError as e:
        logger.error(f"XML parse error for path '{path}': {e}")
        return None


# Child tag names inside <contents> that represent navigable / downloadable nodes.
# "text" is the terminal (downloadable) node; the others are containers to recurse.
_NODE_TAGS = ("corpus", "author", "work", "text")


def _child_text(elem, local_name):
    """Return the text of the first direct child with the given local name, or ''."""
    ns_name = f"{{{CC_NS}}}{local_name}"
    for child in elem:
        if child.tag == ns_name:
            return (child.text or "").strip()
    return ""


def get_collection_contents(session, path="/"):
    """
    Return direct children of <contents> at the given path.
    Each entry: idno, title, type (corpus|author|work|text), path, word_count.
    """
    xml = navigate(session, path)
    if xml is None:
        return []

    items = []
    contents = xml.find(f"{{{CC_NS}}}contents")
    if contents is None:
        return items

    for child in contents:
        # Strip namespace from the tag to get the local name
        local = child.tag.replace(f"{{{CC_NS}}}", "")
        if local not in _NODE_TAGS:
            continue

        # <name> is inside <name_data> at deeper levels, or a direct child at the root
        name = _child_text(child, "name")
        if not name:
            name_data = child.find(f"{{{CC_NS}}}name_data")
            if name_data is not None:
                inner = name_data.find(f"{{{CC_NS}}}name")
                if inner is not None and inner.text:
                    name = inner.text.strip()

        idno = _child_text(child, "idno") or _child_text(child, "cc_idno")
        if not idno:
            continue

        wc_text = _child_text(child, "words_count") or _child_text(child, "word_count")
        try:
            word_count = int(wc_text) if wc_text else 0
        except ValueError:
            word_count = 0

        items.append({
            "idno": idno,
            "title": name or f"[unnamed {local} {idno}]",
            "type": local,
            "path": f"/{idno}",
            "word_count": word_count,
        })

    return items


def discover_all_texts(session, path="/", depth=0, max_depth=6):
    """
    Recursively discover all downloadable texts in a collection.
    Returns a flat list of text entries with their full paths.
    """
    if depth > max_depth:
        logger.warning(f"Max depth reached at path: {path}")
        return []

    items = get_collection_contents(session, path)
    texts = []

    for item in items:
        if item["type"] == "text":
            texts.append(item)
            logger.info(f"  Found text: {item['title']} (idno={item['idno']}, ~{item['word_count']} words)")
        else:
            # This is a collection/author/work node — recurse into it
            indent = "  " * (depth + 1)
            logger.info(f"{indent}Entering: {item['title']} ({item['type']})")
            sub_texts = discover_all_texts(session, item["path"], depth + 1, max_depth)
            texts.extend(sub_texts)

    return texts


# =============================================================================
# Downloading texts
# =============================================================================

def download_text_xml(session, idno, output_path):
    """
    Download a single text as TEI XML from Corpus Corporum.

    Uses the download.php endpoint with type=file-xml.
    """
    try:
        resp = session.get(
            DOWNLOAD_URL,
            params={"type": "file-xml", "idno": idno},
            timeout=60,
            stream=True,
        )
        resp.raise_for_status()

        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Write the file
        with open(output_path, 'wb') as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)

        file_size = output_path.stat().st_size
        logger.info(f"  Downloaded: {output_path.name} ({file_size:,} bytes)")
        time.sleep(DELAY_BETWEEN_DOWNLOADS)
        return True

    except requests.RequestException as e:
        logger.error(f"  Download failed for idno={idno}: {e}")
        return False


def download_text_pos_xml(session, idno, output_path):
    """
    Download a single text as lemmatised POS-tagged TEI XML.
    This version includes part-of-speech tags — very useful for NLP.
    """
    try:
        resp = session.get(
            DOWNLOAD_URL,
            params={"type": "file-pos-xml", "idno": idno},
            timeout=60,
            stream=True,
        )
        resp.raise_for_status()

        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'wb') as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)

        file_size = output_path.stat().st_size
        logger.info(f"  Downloaded POS: {output_path.name} ({file_size:,} bytes)")
        time.sleep(DELAY_BETWEEN_DOWNLOADS)
        return True

    except requests.RequestException as e:
        logger.error(f"  POS download failed for idno={idno}: {e}")
        return False


def sanitize_filename(name, max_length=80):
    """Create a safe filename from a text title."""
    # Replace problematic characters
    safe = name.replace("/", "_").replace("\\", "_").replace(":", "_")
    safe = safe.replace("?", "").replace("*", "").replace('"', "")
    safe = safe.replace("<", "").replace(">", "").replace("|", "")
    safe = safe.strip(". ")
    if len(safe) > max_length:
        safe = safe[:max_length].rstrip(". ")
    return safe or "unnamed"


# =============================================================================
# Sidecar file generation
# =============================================================================

def create_sidecar(text_entry, output_dir, collection_name):
    """Create a .source.json sidecar file for a downloaded text."""
    sidecar = {
        "corpus": "CatholicCorpus.org",
        "source_name": f"{text_entry['title']} (from {collection_name})",
        "source_url": f"https://mlat.uzh.ch/browser#{text_entry['path']}",
        "upstream_url": "https://mlat.uzh.ch",
        "description": f"Latin text from the {collection_name} collection in Corpus Corporum",
        "language": "Latin",
        "date_downloaded": datetime.now().strftime("%Y-%m-%d"),
        "license": "Non-commercial use permitted; underlying texts are public domain",
        "license_url": None,
        "license_details": "Corpus Corporum permits non-commercial use of TEI XML text data for research. The underlying Migne PL texts (published 1844-1865) are public domain.",
        "attribution_required": True,
        "attribution_text": "Latin texts provided by Corpus Corporum (mlat.uzh.ch), a project of Prof. Philipp Roelli at the University of Zurich.",
        "credit": {
            "digitized_by": "Prof. Philipp Roelli and the Corpus Corporum team, University of Zurich",
            "digitizer_url": "https://mlat.uzh.ch",
            "original_author": text_entry.get("author", "Various"),
            "translator": None,
            "editor": "Various critical editors",
            "publisher": "University of Zurich (digital edition)",
            "publication_year": "2010s-present (digital corpus)",
            "thank_you": "Downloaded from Corpus Corporum, the extraordinary Latin text repository created by Prof. Philipp Roelli at the University of Zurich."
        },
        "format": "TEI XML",
        "estimated_words": str(text_entry.get("word_count", "unknown")),
        "notes": f"Corpus Corporum idno: {text_entry['idno']}. Non-commercial use only."
    }

    safe_name = sanitize_filename(text_entry["title"])
    sidecar_path = output_dir / f"{safe_name}.source.json"
    with open(sidecar_path, 'w', encoding='utf-8') as f:
        json.dump(sidecar, f, indent=2, ensure_ascii=False)

    return sidecar_path


# =============================================================================
# Main download orchestrator
# =============================================================================

def download_collection(session, collection_path, collection_name, output_dir, state):
    """Download all texts in a collection."""
    logger.info(f"\n{'='*60}")
    logger.info(f"COLLECTION: {collection_name}")
    logger.info(f"Path: {collection_path}")
    logger.info(f"Output: {output_dir}")
    logger.info(f"{'='*60}\n")

    # Step 1: Discover all texts
    logger.info("Discovering texts...")
    texts = discover_all_texts(session, collection_path)
    logger.info(f"\nFound {len(texts)} texts in {collection_name}")

    total_words = sum(t.get("word_count", 0) for t in texts)
    logger.info(f"Estimated total words: {total_words:,}")

    # Step 2: Download each text
    downloaded = 0
    failed = 0
    skipped = 0

    for i, text in enumerate(texts, 1):
        idno = text["idno"]

        # Skip if already downloaded (resume support)
        if idno in state["downloaded"]:
            skipped += 1
            continue

        safe_name = sanitize_filename(text["title"])

        # Organize into alphabetical subfolders (A/, B/, C/, etc.)
        # to comply with Hugging Face's 10,000 files per directory limit.
        first_letter = safe_name[0].upper() if safe_name and safe_name[0].isalpha() else "_other"
        text_output_dir = output_dir / first_letter
        text_output_dir.mkdir(parents=True, exist_ok=True)

        xml_path = text_output_dir / f"{safe_name}.xml"

        logger.info(f"\n[{i}/{len(texts)}] {text['title']}")
        logger.info(f"  idno: {idno}, estimated words: {text.get('word_count', '?')}")

        if download_text_xml(session, idno, xml_path):
            # Also try to get the POS-tagged version
            pos_path = text_output_dir / f"{safe_name}.pos.xml"
            download_text_pos_xml(session, idno, pos_path)

            # Create sidecar
            create_sidecar(text, text_output_dir, collection_name)

            state["downloaded"].append(idno)
            downloaded += 1
        else:
            state["failed"].append({"idno": idno, "title": text["title"], "path": text["path"]})
            failed += 1

        # Save state periodically
        if i % 10 == 0:
            save_state(state)
            logger.info(f"  [Progress saved: {downloaded} downloaded, {failed} failed, {skipped} skipped]")

    save_state(state)

    logger.info(f"\n{'='*60}")
    logger.info(f"COLLECTION COMPLETE: {collection_name}")
    logger.info(f"  Downloaded: {downloaded}")
    logger.info(f"  Failed: {failed}")
    logger.info(f"  Skipped (already downloaded): {skipped}")
    logger.info(f"{'='*60}\n")

    return {"downloaded": downloaded, "failed": failed, "skipped": skipped, "total": len(texts)}


def list_collections(session):
    """List all available top-level collections."""
    logger.info("Fetching collection list from Corpus Corporum...\n")

    root_items = get_collection_contents(session, "/")

    if root_items:
        logger.info("Collections found on server:")
        for item in root_items:
            logger.info(f"  [{item['idno']}] {item['title']} ({item['type']}, ~{item['word_count']:,} words)")
    else:
        logger.info("Could not fetch live collection list. Known collections:")
        for key, info in sorted(KNOWN_COLLECTIONS.items(), key=lambda x: x[1]["priority"]):
            logger.info(f"  [{key}] {info['name']}: {info['description']}")

    return root_items


# =============================================================================
# Alternative approach: BaseX REST API
# =============================================================================

def try_basex_api(session):
    """
    Attempt to use the BaseX REST API directly.
    The site exposes a basex endpoint that accepts XQuery function calls.

    Example endpoint: /basex?function=navigate&path=/&mode=collections
    """
    logger.info("Attempting BaseX REST API access...")

    try:
        # Try the navigate function
        resp = session.get(
            BASEX_URL,
            params={
                "function": "navigate",
                "path": "/",
                "mode": "collections",
            },
            timeout=30,
        )

        if resp.status_code == 200:
            try:
                root = etree.fromstring(resp.content)
                # BaseX returns HTTP 200 with an <error> body when the direct
                # REST endpoint is not configured. Treat that as failure so we
                # fall back to navigate.php.
                local = root.tag.replace(f"{{{CC_NS}}}", "")
                if local == "error" or not len(root):
                    logger.info("BaseX REST endpoint returned an error body — falling back to navigate.php")
                    return None
                logger.info(f"BaseX API accessible (root tag: {local})")
                return root
            except etree.XMLSyntaxError:
                logger.info(f"BaseX response is not XML. Content preview: {resp.text[:200]}")
                return None
        else:
            logger.warning(f"BaseX API returned status {resp.status_code}")
            return None

    except requests.RequestException as e:
        logger.warning(f"BaseX API not accessible: {e}")
        return None


# =============================================================================
# CLI Entry Point
# =============================================================================

def main():
    global DELAY_BETWEEN_REQUESTS, DELAY_BETWEEN_DOWNLOADS
    parser = argparse.ArgumentParser(
        description="Download Latin texts from Corpus Corporum (mlat.uzh.ch)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                          Download all collections (PL first)
  %(prog)s --collection PL          Download Patrologia Latina only
  %(prog)s --list                   List available collections
  %(prog)s --resume                 Resume an interrupted download
  %(prog)s --pos-only               Download only POS-tagged XML versions
  %(prog)s --delay 3.0              Increase delay between requests (be kind)
        """
    )
    parser.add_argument("--collection", "-c", type=str, help="Download only this collection (use --list to see options)")
    parser.add_argument("--list", "-l", action="store_true", help="List available collections and exit")
    parser.add_argument("--resume", "-r", action="store_true", help="Resume a previously interrupted download")
    parser.add_argument("--delay", "-d", type=float, default=DELAY_BETWEEN_REQUESTS, help="Seconds between requests (default: 1.5)")
    parser.add_argument("--output", "-o", type=str, default=str(OUTPUT_DIR), help="Output directory")
    parser.add_argument("--pos-only", action="store_true", help="Download only POS-tagged versions")
    parser.add_argument("--dry-run", action="store_true", help="Discover texts but don't download")
    parser.add_argument("--all", action="store_true", help="Discover and download ALL corpora on the server (not just KNOWN_COLLECTIONS)")

    args = parser.parse_args()

    DELAY_BETWEEN_REQUESTS = args.delay
    DELAY_BETWEEN_DOWNLOADS = args.delay * 1.3

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    session = create_session()

    # First try the BaseX API
    basex_result = try_basex_api(session)
    if basex_result is not None:
        logger.info("Using BaseX REST API for navigation.")

    if args.list:
        list_collections(session)
        return

    # Load state for resume
    state = load_state() if args.resume else {"downloaded": [], "failed": [], "last_collection": None, "last_path": None}

    # Determine which collections to download
    if args.collection:
        collections_to_download = [args.collection]
    elif args.all:
        # Discover every corpus on the server and download them all
        logger.info("Discovering all corpora on the server...")
        root_items = get_collection_contents(session, "/")
        if root_items:
            # Sort known collections first (by priority), then the rest alphabetically
            known_ids = set(KNOWN_COLLECTIONS.keys())
            known = [i for i in root_items if i["idno"] in known_ids]
            unknown = [i for i in root_items if i["idno"] not in known_ids]
            known.sort(key=lambda i: KNOWN_COLLECTIONS.get(i["idno"], {}).get("priority", 999))
            unknown.sort(key=lambda i: i["title"])
            ordered = known + unknown
            collections_to_download = [i["idno"] for i in ordered]
            # Register unknown corpora so they get proper names in output
            for i in unknown:
                KNOWN_COLLECTIONS[i["idno"]] = {"name": i["title"], "priority": 999}
            logger.info(f"Found {len(collections_to_download)} corpora to download")
        else:
            logger.warning("Could not discover corpora; falling back to KNOWN_COLLECTIONS")
            collections_to_download = sorted(
                KNOWN_COLLECTIONS.keys(),
                key=lambda k: KNOWN_COLLECTIONS[k]["priority"]
            )
    else:
        # Download known collections, prioritizing PL
        collections_to_download = sorted(
            KNOWN_COLLECTIONS.keys(),
            key=lambda k: KNOWN_COLLECTIONS[k]["priority"]
        )

    results = {}
    for coll_key in collections_to_download:
        coll_info = KNOWN_COLLECTIONS.get(coll_key, {"name": coll_key})
        coll_name = coll_info.get("name", coll_key)
        coll_dir = output_dir / sanitize_filename(coll_name)
        coll_dir.mkdir(parents=True, exist_ok=True)

        if args.dry_run:
            logger.info(f"\n[DRY RUN] Discovering texts in {coll_name}...")
            texts = discover_all_texts(session, coll_key)
            logger.info(f"Would download {len(texts)} texts")
            total_words = sum(t.get("word_count", 0) for t in texts)
            logger.info(f"Estimated total words: {total_words:,}")
        else:
            result = download_collection(session, coll_key, coll_name, coll_dir, state)
            results[coll_key] = result

    # Summary
    if results:
        logger.info(f"\n{'='*60}")
        logger.info("DOWNLOAD SUMMARY")
        logger.info(f"{'='*60}")
        total_downloaded = 0
        total_failed = 0
        for key, result in results.items():
            coll_name = KNOWN_COLLECTIONS.get(key, {}).get("name", key)
            logger.info(f"  {coll_name}: {result['downloaded']}/{result['total']} downloaded, {result['failed']} failed")
            total_downloaded += result["downloaded"]
            total_failed += result["failed"]
        logger.info(f"\n  TOTAL: {total_downloaded} downloaded, {total_failed} failed")
        logger.info(f"{'='*60}")


if __name__ == "__main__":
    main()
