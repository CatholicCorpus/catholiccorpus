# Text Extraction Gaps

This document tracks files that were not successfully converted to plain text
in the v1.1 extraction run. These gaps are targeted for resolution in the
v1.2 OCR Enhancement milestone.

## Oversized PDFs (skipped — exceeds 200 MB limit)

These files are too large for page-at-a-time extraction with `pdfplumber` and
would require chunked processing or dedicated OCR tooling.

| Task | File | Size | Notes |
|------|------|------|-------|
| 09_archive_and_misc | `hagiography/butlers_lives/butlers_complete_edition.pdf` | 260 MB | Butler's Lives of the Saints, complete edition |
| 11_catholic_bible | `haydock/haydocks_douay_rheims.pdf` | 380 MB | Haydock Douay-Rheims Bible, complete |
| 14_liturgical_expansion | `breviarium/breviarium_romanum_1942.pdf` | 472 MB | Breviarium Romanum, 1942 edition |
| 14_liturgical_expansion | `breviarium/breviarium_romanum_1942_pars_aestiva.pdf` | 444 MB | Breviarium Romanum, summer part |
| 14_liturgical_expansion | `missale/missale_romanum_1962.pdf` | 297 MB | Missale Romanum, 1962 edition |

**Total: 5 files, ~1.85 GB of raw source not yet extracted.**

## Empty Extractions (115 files)

These files were processed but produced no usable text. Common causes:

- Scanned image-only PDFs with no embedded text layer (most common)
- PDFs where all pages failed individually but the file itself opened
- XML/HTML files with only markup and no text content

The empty extractions are distributed across:

| Task | Empty count |
|------|-------------|
| 01_git_repos | 62 |
| 08_liturgical_and_hymns | 45 |
| 02_corpus_corporum | 3 |
| 14_liturgical_expansion | 3 |
| 09_archive_and_misc | 1 |
| 11_catholic_bible | 1 |

The 62 empty files in 01_git_repos are likely binary or non-text files
(e.g., `.xml` schema files with no prose content). The 45 in
08_liturgical_and_hymns are likely hymn notation files without text lyrics.

## .pos.xml Files (9,932 skipped by design)

POS-tagged XML files from Corpus Corporum were intentionally skipped because
the corresponding `.xml` files contain the same text content without POS markup.
This is not a gap — it avoids duplication.

## Resolution Plan

The oversized PDFs and image-only PDFs will be addressed in the **v1.2 OCR
Enhancement** milestone, which will:

1. Chunk large PDFs into manageable segments for extraction
2. Run Tesseract or similar OCR on image-only scans
3. Produce quality comparison reports (OCR output vs. existing text)
