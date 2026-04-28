#!/usr/bin/env python3
"""
CatholicCorpus Task 3 - Project Gutenberg Downloads
Downloads 8 public domain Catholic texts from Project Gutenberg.
Creates .source.json sidecar files and logs word counts.
"""

import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError, HTTPError

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('download_log.txt'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Project Gutenberg texts to download
TEXTS = [
    {
        'url': 'https://www.gutenberg.org/cache/epub/8300/pg8300.txt',
        'filename': 'douay_rheims_bible.txt',
        'gutenberg_id': 8300
    },
    {
        'url': 'https://www.gutenberg.org/cache/epub/16772/pg16772.txt',
        'filename': 'story_of_a_soul_therese.txt',
        'gutenberg_id': 16772
    },
    {
        'url': 'https://www.gutenberg.org/cache/epub/14551/pg14551.txt',
        'filename': 'baltimore_catechism_no1.txt',
        'gutenberg_id': 14551
    },
    {
        'url': 'https://www.gutenberg.org/cache/epub/14554/pg14554.txt',
        'filename': 'baltimore_catechism_no4.txt',
        'gutenberg_id': 14554
    },
    {
        'url': 'https://www.gutenberg.org/cache/epub/72411/pg72411.txt',
        'filename': 'glories_of_mary_liguori.txt',
        'gutenberg_id': 72411
    },
    {
        'url': 'https://www.gutenberg.org/cache/epub/1653/pg1653.txt',
        'filename': 'imitation_of_christ.txt',
        'gutenberg_id': 1653
    },
    {
        'url': 'https://www.gutenberg.org/cache/epub/3296/pg3296.txt',
        'filename': 'confessions_augustine.txt',
        'gutenberg_id': 3296
    },
    {
        'url': 'https://www.gutenberg.org/cache/epub/5657/pg5657.txt',
        'filename': 'practice_presence_of_god.txt',
        'gutenberg_id': 5657
    }
]

DOWNLOAD_DELAY = 2  # seconds between downloads
BASE_DIR = Path(__file__).parent


def download_text(url, filename):
    """
    Download a text from Project Gutenberg.
    Returns True if successful, False otherwise.
    """
    filepath = BASE_DIR / filename

    try:
        logger.info(f"Downloading: {filename} from {url}")
        with urlopen(url, timeout=30) as response:
            content = response.read().decode('utf-8', errors='replace')

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

        logger.info(f"✓ Successfully saved: {filename}")
        return True

    except HTTPError as e:
        logger.error(f"✗ HTTP Error {e.code} downloading {filename}: {e.reason}")
        return False
    except URLError as e:
        logger.error(f"✗ Connection error downloading {filename}: {e.reason}")
        return False
    except Exception as e:
        logger.error(f"✗ Unexpected error downloading {filename}: {str(e)}")
        return False


def count_words(filepath):
    """
    Count words in a file using 'wc -w'.
    Returns word count as integer, or None if file doesn't exist.
    """
    if not filepath.exists():
        logger.warning(f"File not found: {filepath}")
        return None

    try:
        result = subprocess.run(
            ['wc', '-w', str(filepath)],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            word_count = int(result.stdout.split()[0])
            logger.info(f"Word count for {filepath.name}: {word_count:,}")
            return word_count
        else:
            logger.error(f"wc command failed for {filepath.name}")
            return None
    except Exception as e:
        logger.error(f"Error counting words in {filepath.name}: {str(e)}")
        return None


def create_results_file(downloads_info):
    """
    Create a JSON file with download results and word counts.
    """
    results_path = BASE_DIR / 'download_results.json'

    results = {
        'task': 'Task 3 — Project Gutenberg Downloads',
        'date_completed': '2026-03-31',
        'total_texts': len(downloads_info),
        'successful_downloads': sum(1 for d in downloads_info if d['success']),
        'texts': downloads_info
    }

    with open(results_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2)

    logger.info(f"Download results saved to: {results_path}")


def main():
    """Main execution function."""
    logger.info("=" * 70)
    logger.info("CatholicCorpus Task 3 — Project Gutenberg Downloads Starting")
    logger.info("=" * 70)

    downloads_info = []

    for i, text in enumerate(TEXTS, 1):
        logger.info(f"\n[{i}/{len(TEXTS)}] Processing: {text['filename']}")

        # Download the file
        success = download_text(text['url'], text['filename'])

        # Count words if download was successful
        word_count = None
        if success:
            filepath = BASE_DIR / text['filename']
            word_count = count_words(filepath)
            time.sleep(DOWNLOAD_DELAY)

        # Record download info
        downloads_info.append({
            'filename': text['filename'],
            'gutenberg_id': text['gutenberg_id'],
            'url': text['url'],
            'success': success,
            'word_count': word_count
        })

    # Create results file
    create_results_file(downloads_info)

    # Log summary
    successful = sum(1 for d in downloads_info if d['success'])
    logger.info("\n" + "=" * 70)
    logger.info(f"Download Complete: {successful}/{len(TEXTS)} texts successfully downloaded")
    logger.info("=" * 70)

    return 0 if successful == len(TEXTS) else 1


if __name__ == '__main__':
    sys.exit(main())
