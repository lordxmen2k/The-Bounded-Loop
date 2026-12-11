#!/bin/sh
# Compile each chapter on its own and report the ones that fail.
# Usage: sh build/bisect.sh > /tmp/bisect.txt 2>&1
cd "$(dirname "$0")/../source"
for f in chapters/ch*.tex; do
  n=$(basename "$f" .tex)
  printf '\\documentclass[11pt,twoside,openany]{book}\n\\input{preamble}\n\\begin{document}\n\\input{chapters/%s}\n\\end{document}\n' "$n" > _drv.tex
  xelatex -interaction=nonstopmode -output-directory=/tmp _drv.tex >/tmp/d_$n.log 2>&1
  c=$(grep -E "^! " /tmp/d_$n.log | grep -v 'Unable to load picture' | grep -v 'Division by 0' | sort -u | head -3 | tr '\n' ' ')
  if [ -n "$c" ]; then printf '%-8s %s\n' "$n" "$c"; fi
done
rm -f _drv.tex
echo BISECT_DONE
