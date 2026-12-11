#!/bin/sh
# Build the front and back covers.
#
# The artwork is a generated image, held in the repository at print
# resolution (300 DPI at the 6 x 9 in trim), and the typography is set
# in LaTeX over it. The finished cover is therefore vector text over a
# DCTDecode JPEG, which keeps the file small and makes the cover
# typography identical to the book's own.
#
# The plates are not drawn by this script. They were drawn in code for
# earlier titles in the series; for this title the plate is a generated
# image, and the history is in research/cover_draw.json.
#
# Usage: ./build/make_covers.sh
set +e
cd "$(dirname "$0")/.."
ROOT=$(pwd)

mkdir -p "$HOME/.fonts"
cp fonts/Outfit-*.ttf fonts/JetBrainsMono-*.ttf fonts/DejaVuSansMono-*.ttf "$HOME/.fonts/" 2>/dev/null || true
fc-cache -f >/dev/null 2>&1 || true

# 1. the plates
for art in cover_front_art cover_back_art; do
  if [ ! -f "figures/$art.jpg" ]; then
    echo "MISSING: figures/$art.jpg"; exit 1; fi
done

# 2. the typography
#
# The same epoch as the book, so the cover PDFs come out byte-for-byte the
# same on every run and the plates in the release are the plates in the
# book.
SOURCE_DATE_EPOCH=1796958000
FORCE_SOURCE_DATE=1
export SOURCE_DATE_EPOCH FORCE_SOURCE_DATE
for name in cover_front cover_back; do
  # two runs: the page anchors used by remember picture only resolve on the
  # second pass
  ( cd source && xelatex -interaction=nonstopmode -halt-on-error "$name.tex" >/dev/null \
    && xelatex -interaction=nonstopmode -halt-on-error "$name.tex" >/dev/null ) || {
    echo "FAILED: $name"; exit 1; }
  cp "source/$name.pdf" "figures/$name.pdf"
  # 300 DPI raster copy for anyone who needs one
  pdftoppm -png -r 300 -singlefile "figures/$name.pdf" "figures/$name"
  echo "wrote figures/$name.pdf and figures/$name.png"
done