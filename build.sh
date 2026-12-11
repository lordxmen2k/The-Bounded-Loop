#!/bin/sh
# Build "The Bounded Loop" to PDF.
# Usage: ./build.sh
set +e
cd "$(dirname "$0")"
SRC=source
OUT=output
mkdir -p "$OUT"

# 0. make the book fonts available to fontconfig (Outfit, DejaVu Sans Mono)
mkdir -p "$HOME/.fonts"
cp fonts/Outfit-*.ttf fonts/DejaVuSansMono-*.ttf "$HOME/.fonts/" 2>/dev/null || true
fc-cache -f >/dev/null 2>&1 || true

# 1. word count from the book's own source text
python3 - <<'PY'
import re, pathlib
src = pathlib.Path("source")
files = sorted(src.glob("chapters/*.tex")) + [src/"frontmatter.tex", src/"backmatter.tex"]
words = 0
for f in files:
    t = f.read_text(encoding="utf-8")
    t = re.sub(r"\\(begin|end)\{[^}]*\}(\[[^\]]*\])?", " ", t)
    t = re.sub(r"\\[a-zA-Z@]+\*?(\[[^\]]*\])?", " ", t)
    t = re.sub(r"[{}$^_&~\\]", " ", t)
    t = re.sub(r"\s+", " ", t)
    words += len([w for w in t.split() if re.search(r"[A-Za-z0-9]", w)])
pathlib.Path("source/generated.tex").write_text(
    "\\newcommand{\\bookPages}{PLACEHOLDER_PAGES}\n"
    "\\newcommand{\\bookWords}{PLACEHOLDER_WORDS}\n", encoding="utf-8")
print("body word count:", words)
pathlib.Path("source/.wordcount").write_text(str(words), encoding="utf-8")
PY

# 1b. figures: every figure is computed by build/make_figures.py.
python3 build/make_figures.py >/dev/null || echo "WARNING: make_figures.py failed"

# 2. typeset
#
# The build is reproducible: SOURCE_DATE_EPOCH is pinned to the book's facts
# date and FORCE_SOURCE_DATE is set, so xelatex writes a fixed creation date
# and the PDF comes out byte-for-byte the same on every run. A reader who
# clones the repository and rebuilds gets the same bytes.
SOURCE_DATE_EPOCH=1796958000
FORCE_SOURCE_DATE=1
export SOURCE_DATE_EPOCH FORCE_SOURCE_DATE
cd "$SRC"
# -file-line-error names the file and the line of every error, which is the
# only practical way to find a malformed table among forty chapters.
xelatex -file-line-error -interaction=nonstopmode main.tex >/dev/null || true
xelatex -file-line-error -interaction=nonstopmode main.tex >/dev/null
if [ -f main.aux ]; then makeindex -q main.idx 2>/dev/null || true; fi
xelatex -file-line-error -interaction=nonstopmode main.tex >/dev/null
xelatex -file-line-error -interaction=nonstopmode main.tex >/dev/null

# 3. page count, then refresh the colophon.
#
# The count has to converge. Injecting it changes the colophon's text,
# which can repaginate the book, which changes the count. So the
# number is read, injected, and re-read after the passes that follow;
# if it moved, the new number is injected and the passes are run again.
# The loop stops when the number stops moving, and fails loudly if it
# will not settle.
WORDS=$(cat .wordcount)
PAGES=""
for attempt in 1 2 3 4 5; do
  TOTAL=$(pdfinfo main.pdf | awk '/^Pages:/{print $2}')
  WANT=$((TOTAL - 2))      # exclude the front and back cover leaves
  if [ "$PAGES" = "$WANT" ]; then
    break                   # settled
  fi
  PAGES=$WANT
  python3 - "$PAGES" "$WORDS" <<'PY'
import sys, pathlib
pages, words = sys.argv[1], int(sys.argv[2])
formatted = f"{words:,}"
pathlib.Path("generated.tex").write_text(
    "\\newcommand{\\bookPages}{" + pages + "}\n"
    "\\newcommand{\\bookWords}{" + formatted + "}\n", encoding="utf-8")
PY
  xelatex -interaction=nonstopmode main.tex >/dev/null
  xelatex -interaction=nonstopmode main.tex >/dev/null
done
TOTAL=$(pdfinfo main.pdf | awk '/^Pages:/{print $2}')
FINAL=$((TOTAL - 2))
if [ "$FINAL" != "$PAGES" ]; then
  echo "ERROR: the page count did not settle (colophon says $PAGES, book has $FINAL)"
  exit 1
fi
cd ..
cp "$SRC/main.pdf" "$OUT/The-Bounded-Loop.pdf"
echo "PAGES=$PAGES (of $TOTAL including covers)  WORDS=$WORDS"
pdfinfo "$OUT/The-Bounded-Loop.pdf" | head -12
