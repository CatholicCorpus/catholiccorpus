# Task 17 — Modern Magisterium (post-1928)

## ⚠️ Redistribution notice

The files produced by `download_script.py` are **copyrighted** by
Libreria Editrice Vaticana (LEV) and/or the USCCB (for the official
English Catechism). They are **not** to be redistributed.

- The **code** in this folder (MIT-licensed) may be freely republished.
- The **downloaded output** (PDFs / HTML under `vatican_ii/`,
  `catechism_1992/`, `code_canon_law_1983/`, `encyclicals_post1928/`)
  must remain local to your own machine.

A `.gitignore` in this folder excludes downloads from any public commit.

## Contents

- **Vatican II** — all 16 official documents (4 constitutions,
  9 decrees, 3 declarations), English translations from vatican.va.
- **Catechism of the Catholic Church** (1992 / 1997) — HTML index and
  front matter. For a full mirror run:
  `wget -r -np -nd -A '*.HTM' https://www.vatican.va/archive/ENG0015/`
- **Code of Canon Law** (1983) — index in English and Latin.
  For a full mirror run:
  `wget -r -np -nd -A '*.html' https://www.vatican.va/archive/cod-iuris-canonici/`
- **Encyclicals** — representative post-1928 encyclicals from
  Pius XI through Francis (Casti Connubii, Humanae Vitae, Laudato Si',
  Fratelli Tutti, Veritatis Splendor, Fides et Ratio, and many more).

## Usage

    python3 download_script.py

The script will print the redistribution notice and then **pause to ask
you to confirm** that you understand the copyright situation and intend
to use the files for personal study only. You must type `I agree`
verbatim — anything else aborts the run and no files are downloaded.

For unattended / scripted runs (e.g., scheduled jobs where you have
already confirmed your intent), bypass the prompt with either:

    python3 download_script.py --i-understand

    # or:
    CATHOLICCORPUS_TASK17_CONFIRMED=yes python3 download_script.py

Each file is accompanied by a `.source.json` sidecar recording the
source URL, copyright holder, and redistribution restriction.

## Source

All files are fetched from the official Vatican website,
<https://www.vatican.va/>.
