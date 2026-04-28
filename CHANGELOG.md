# Changelog

All notable changes to CatholicCorpus are documented in this file. This project uses semantic versioning.

## v0.9.0 (2026-04-28)

Initial public release of the raw corpus and tooling.

### Added

- 16 collections spanning 2,000 years of the Catholic intellectual tradition
- 67,772 content files totaling 35.9 GB (PDF, TEI XML, EPUB, HTML, TXT)
- Idempotent download scripts for all collections (one `download_script.py` per task)
- Shared `archive_helpers.py` with archive.org rate limiting, circuit breaker, and lending-restricted detection
- `build_manifest.py` for regenerating the machine-readable manifest and summary
- Provenance tracking via `_source.json` sidecars documenting source URL, license, and attribution for each file
- `text_extraction/extract_text.py` pipeline (code for review; extraction not yet run)
- Project website source (`_website/`)
- Documentation: README, LICENSE_NOTES, ACKNOWLEDGMENTS, BACKLOG, LENDING_RESTRICTED, LIMITATIONS, ROADMAP, CONTRIBUTING

### Collections included

- 01: Git Repos (CSEL, Aquinas Opera Omnia, Septuagint, Byzantine Text, eBible)
- 02: Corpus Corporum (Patrologia Latina + 29 Latin/Greek corpora from mlat.uzh.ch)
- 03: Gutenberg (Douay-Rheims, Imitation of Christ, Baltimore Catechism)
- 04: Direct Downloads (Clementine Vulgate, SBLGNT, Canon Law 1917, Roman Catechism)
- 05: CCEL (Ante-Nicene/Nicene Fathers, Summa Theologiae, devotional classics)
- 06: Catholic Encyclopedia (complete 1913 edition, 15 volumes)
- 07: Latin and Franciscan (Anselm, Peter Lombard, Bonaventure, Scotus, Ockham)
- 08: Liturgical and Hymns (Divine Office, hymns, pre-1928 papal encyclicals)
- 09: Archive and Misc (Council of Trent, Golden Legend, Butler's Lives, Albert the Great)
- 11: Catholic Bible (Douay-Rheims, Haydock annotated Bible, Lapide Commentary)
- 12: English Catholic Thinkers (Newman 33 vols, Chesterton 7, Belloc 5)
- 13: Mystics (Therese, Julian of Norwich, Catherine of Siena, Ignatius)
- 14: Liturgical Expansion (Liber Usualis, Missale Romanum, Rituale, Breviarium)
- 15: Late Scholastics (Suarez 27 vols, Bellarmine, Cajetan, a Lapide, Banez, Molina)
- 16: Patrologia Graeca (159 of 161 Migne PG volumes)
- 17: Modern Magisterium (script only; content is copyrighted and not redistributed)

### Known issues

- Patrologia Graeca vols 16 and 86 not found on archive.org
- 23 archive.org items are lending-restricted (borrow-only)
- Text extraction pipeline not yet run
- No token counts or deduplication analysis yet
- No formal dataset card or DOI

## Planned: v1.0.0

See [ROADMAP.md](ROADMAP.md) for the full definition of done. Key additions will include: token counts, dataset card, DOI, schema documentation, and Hugging Face publication.
