# Limitations

This document describes what CatholicCorpus contains, what it does not contain, and why. Read this before using the corpus for research, training, or building applications.

## Scope Statement

CatholicCorpus is a textual archive. It is not a magisterial publication, not a theological reference work, and not a catechetical tool. The texts are presented as historical documents. Users are responsible for theological interpretation, contextual understanding, and appropriate citation. The inclusion of a text does not imply endorsement of its content, and the absence of a text does not imply rejection.

## Missing Content

### Patrologia Graeca volumes 16 and 86

Two of 161 Migne Patrologia Graeca volumes could not be located on archive.org under any search pattern. Volume 16 likely contains material from Eusebius or Hippolytus; volume 86 from Sophronius or Maximus Confessor. The corpus achieves 98.8% coverage of the PG without them. Alternative sources (Google Books, HathiTrust, BnF Gallica) have not yet been checked.

### 23 lending-restricted items

Twenty-three texts on archive.org are classified as "borrow-only" under the Internet Archive's controlled digital lending program. These cannot be bulk-downloaded without an authenticated lending session. They are documented in `LENDING_RESTRICTED.md` with titles and URLs. Most are 20th-century editions (Chesterton, Belloc, Ignatius of Loyola) that may have alternative public-domain editions available elsewhere.

### Modern Magisterium (Task 17)

Post-1928 Vatican documents (Vatican II, the 1983 Code of Canon Law, the Catechism of the Catholic Church, and papal encyclicals since Pius XI) are under copyright held by Libreria Editrice Vaticana (LEV). Task 17 includes download scripts that retrieve these from vatican.va, but the downloaded content is not redistributed with the corpus. Users who run the scripts accept responsibility for their own use under applicable copyright law.

### Text extraction not yet run

The `text_extraction/` folder contains a pipeline for converting all source formats (PDF, EPUB, HTML, TEI XML) into plain text. This code is included for community review but has not been executed. No pre-built extracted text layer is included in v0.9.0. See the [ROADMAP](ROADMAP.md) for when this will ship.

## Quality Limitations

### OCR error rates vary by collection

Texts sourced from archive.org were typically scanned from physical books using automated OCR. Error rates depend on the age of the scan, the print quality of the original, and whether the archive.org item has been manually corrected. In practice:

- **Low error rate**: Task 02 (Corpus Corporum) texts are TEI XML produced by academic projects with manual correction. Task 03 (Gutenberg) texts are human-proofread.
- **Moderate error rate**: Task 05 (CCEL), Task 06 (Catholic Encyclopedia), Tasks 11-13 (Bible, English Catholic Thinkers, Mystics) are mostly digital-native PDFs with embedded text layers.
- **Higher error rate**: Task 16 (Patrologia Graeca), Task 14 (Liturgical Expansion), Task 15 (Late Scholastics) include 19th-century books with dense Latin/Greek typography that challenges OCR engines.

No systematic OCR quality scoring has been performed yet. This is planned for v1.2.0.

### Edition-recency bias

The majority of Latin texts come from 19th-century editions (Migne's Patrologia Latina, 1844-1865, and Patrologia Graeca, 1857-1866). These are pre-critical-text editions that may differ from modern critical editions in readings, paragraph divisions, and attribution. Researchers working on textual criticism should be aware that Migne's text is not always the best available text of a given author; it is the most complete single collection.

In plain English: these are the versions that were available when the books were first printed in the 1800s. Newer, more carefully edited versions exist for many of these texts but are often still under copyright.

### No critical apparatus

The corpus contains running text only. Variant readings, manuscript witnesses, editorial footnotes, and critical apparatus (the scholarly notes that track differences between manuscript copies) are not included even where the source edition contained them. This is a limitation of the digitization sources, not an editorial choice.

### English-translation availability bias

English translations are available for a minority of the corpus. The Patrologia Latina (the largest single collection at ~17,000 texts) is entirely in Latin with no parallel English. Researchers working only in English will find usable content primarily in Tasks 03, 05, 08 (encyclicals), 11, 12, and 13. The corpus is weighted toward Latin and Greek primary sources.

### Gendered period language

Historical Catholic texts use language conventions of their era. This includes masculine generics, gendered theological metaphors, and social assumptions that differ from contemporary usage. The corpus preserves these as historical facts about the texts. They are not editorial choices by this project.

## What This Corpus Is Not

- **Not a catechetical resource.** Do not use as ground truth for answering questions about current Catholic teaching. Doctrinal development means earlier texts may not reflect current magisterial positions.
- **Not a liturgical generation tool.** Do not use to generate liturgical texts (prayers, blessings, readings) for actual liturgical use without ecclesiastical review. Generated text is not approved text.
- **Not a source for theological assertion without citation.** Any claim derived from this corpus should cite the specific source text (author, work, edition, and ideally Patrologia Latina volume:column or equivalent reference), not "CatholicCorpus" as a monolithic authority.

## Bias Considerations for ML Training

If you are using this corpus to train or fine-tune a language model, be aware of:

- **Catholic-canonical bias.** The corpus contains texts from the Catholic tradition specifically. It does not represent Orthodox, Protestant, or other Christian traditions, nor non-Christian perspectives on the same theological questions.
- **Temporal distribution.** The Patristic and Medieval periods are heavily represented (via the Patrologia Latina and Graeca). Modern theology (post-1928) is largely absent due to copyright. The corpus does not represent 20th/21st-century Catholic thought proportionally.
- **Genre distribution.** Systematic theology, biblical commentary, and hagiography are overrepresented relative to homiletics, moral casuistry, or pastoral correspondence, because the former were more frequently published in collected editions that were later digitized.
- **Latin dominance.** Approximately 60-70% of the corpus by volume is Latin. Greek is the next largest component. English texts are a minority, primarily 19th and early 20th century translations.

## Reporting Issues

If you discover errors, missing attribution, or other problems, please open a GitHub issue or write to admin@catholiccorpus.org. See [CONTRIBUTING.md](CONTRIBUTING.md) for the full process.
