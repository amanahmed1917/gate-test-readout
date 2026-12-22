#!/bin/sh
# Rebuild everything from the raw file. Run from anywhere:  sh build.sh
# Needs: the Python venv, Quarto, Google Chrome (it prints the two PDFs), and data/raw/cookie_cats.csv.
set -e
cd "$(dirname "$0")"
. "${VENV:-$HOME/projects/.venv}/bin/activate"

if [ "$1" != "pages" ]; then      # "sh build.sh pages" skips the data steps
  python data_check.py            # is the raw file what we expect?
  python analysis.py              # every number; stops if a cross-check fails
fi
python build_design.py            # CSS, slide theme, chart style and fonts, from tokens.json
python charts.py                  # every chart; stops if two labels overlap
[ -f slides.pdf ] || : > slides.pdf      # Quarto copies the PDFs, so they must exist before the first print
[ -f memo.pdf ] || : > memo.pdf
quarto render                     # the four pages

quarto run print_pdfs.js          # slides.pdf and memo.pdf, printed with headless Chrome
quarto run print_pdfs.js shot figures/tryit.png 1440 870 "tryit.html?missing=789&back=0"    # the README's picture

quarto run check_tryit.js         # the interactive page's sums, against key_numbers.json
python check_numbers.py           # every figure, the wording, the PDFs and privacy, across all four pieces
