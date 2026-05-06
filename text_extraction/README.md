# Text Extraction (v1.1 — Shipped)

> **The extracted text layer is available on Hugging Face:**
> [`CatholicCorpus/catholiccorpus-text`](https://huggingface.co/datasets/CatholicCorpus/catholiccorpus-text)
> — 47,407 plain text files, 5.7 GB, 2.64 billion GPT-2 tokens.
>
> You can also re-run the extraction yourself on the raw corpus using the script below.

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

## Runtime

Extraction ran in approximately 6 hours on an M1 MacBook Air (8 GB RAM):

| Component | Files | Time |
|-----------|------:|------|
| TEI XML (Task 02) | 9,945 | ~8 minutes |
| TXT files | ~33,000 | ~2 minutes |
| HTML/HTM | ~3,000 | ~5 minutes |
| PDFs | ~450 | ~5.5 hours |
| EPUBs | ~157 | ~10 minutes |
| **Total** | **47,407** | **~6 hours** |

## Known limitations

- **Scanned PDFs**: pdfplumber extracts embedded text layers but cannot OCR. Some older archive.org PDFs may yield empty or garbled text. These are logged as "empty" in the summary.
- **Oversized PDFs** (>200 MB): 5 files skipped to avoid memory issues — see [EXTRACTION_GAPS.md](EXTRACTION_GAPS.md) for details.
- **115 empty extractions**: Image-only scans or non-prose XML files that produced no usable text.
- **GABC files** (Gregorian chant notation): Not extracted — these are structured music notation, not prose text.

These gaps are targeted for the **v1.2 OCR Enhancement** milestone (Tesseract OCR + chunked processing for large files).

## Contributing

If you run the extraction and find issues (garbled output, missed files, format-specific bugs), please open an issue or submit a PR. We welcome improvements to the extraction logic, especially for edge-case PDF handling and OCR support.
