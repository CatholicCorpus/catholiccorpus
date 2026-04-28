# Text Extraction (Status: Code Included — Not Yet Run)

> **Note:** This extraction pipeline is included in the initial release for community review.
> The extracted text layer has **not yet been generated**. To produce it, run the script
> below on your local copy of the corpus. A pre-built extracted text layer will be published
> in a future release.

Extracts plain text from all content files across Tasks 01–17, producing an NLP-ready text layer for the entire CatholicCorpus.

## What It Does

For each content file (PDF, EPUB, HTML, XML, TXT), `extract_text.py` produces a plain `.txt` file in a parallel directory structure under `extracted/`. This gives researchers a unified plain-text view of the entire corpus without needing to parse heterogeneous source formats.

### Supported formats

| Format | Method | Notes |
|--------|--------|-------|
| TEI XML | lxml (body text extraction) | Primary format for Task 02 (Corpus Corporum) |
| HTML/HTM | BeautifulSoup (tag stripping) | Divine Office, eBible metadata |
| PDF | pdfplumber (page-by-page) | Archive.org scans, CCEL, encyclopedias |
| EPUB | ebooklib + BeautifulSoup | Patrologia Graeca volumes |
| TXT | Copy as-is | Gutenberg, eBible translations |
| .pos.xml | ZIP extraction + tag stripping | Skipped (duplicates regular XML) |

### What it skips

- `.pos.xml` files (POS-tagged duplicates of the regular TEI XML)
- `_source.json` sidecar files
- `download_script.py` files
- PDFs over 200 MB (likely pure scans needing OCR — logged for manual review)

## Usage

```bash
# Install dependencies
pip install pdfplumber lxml beautifulsoup4 ebooklib

# Extract everything (use caffeinate on macOS for long runs)
cd text_extraction
caffeinate -i python3 extract_text.py

# Extract a single task
python3 extract_text.py --task 05_ccel

# Resume after interruption
python3 extract_text.py --resume

# Preview what would be extracted
python3 extract_text.py --dry-run
```

## Output structure

```
text_extraction/
  extracted/
    01_git_repos/
      AquinasOperaOmnia/
        file1.txt
        file2.txt
    02_corpus_corporum/
      Patrologia Latina (Migne)/
        text1.txt
        text2.txt
    ...
    16_patrologia_graeca/
      volumes/
        PG_001.txt
        PG_002.txt
  _extraction_summary.json    # Stats from last run
  extract_text.log            # Full log
```

## Runtime estimates

| Component | Files | Estimated time |
|-----------|------:|---------------|
| TEI XML (Task 02) | ~15,000 | ~10 minutes |
| TXT files | ~33,000 | ~2 minutes |
| HTML/HTM | ~3,000 | ~5 minutes |
| PDFs | ~450 | ~30-60 minutes |
| EPUBs | ~157 | ~10 minutes |
| **Total** | **~51,000** | **~1-2 hours** |

## Known limitations

- **Scanned PDFs**: pdfplumber extracts embedded text layers but cannot OCR. Some older archive.org PDFs may yield empty or garbled text. These are logged as "empty" in the summary.
- **Oversized PDFs** (>200 MB): Skipped to avoid memory issues. These are primarily high-resolution liturgical facsimiles.
- **GABC files** (Gregorian chant notation): Not extracted — these are structured music notation, not prose text.

## Contributing

If you run the extraction and find issues (garbled output, missed files, format-specific bugs), please open an issue or submit a PR. We welcome improvements to the extraction logic, especially for edge-case PDF handling and OCR support.
