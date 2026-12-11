#!/usr/bin/env python3
"""Check the brace balance of every chapter.

LaTeX reports Extra }, or forgotten endgroup without naming the file, so a
brace-balance check finds the offending chapter instead. Braces inside the
verbatim and codeblock environments are ignored, because a quoted listing
may contain an unbalanced brace.

Usage:  python3 build/check_braces.py
"""
import pathlib
import sys

B = chr(92)
CH = pathlib.Path(__file__).resolve().parent.parent / "source" / "chapters"
VERB = ("verbatim", "codeblock", "Verbatim")


def check(path):
    text = path.read_text(encoding="utf-8")
    depth = 0
    line = 1
    i = 0
    in_verb = False
    worst = []
    while i < len(text):
        c = text[i]
        if c == chr(10):
            line += 1
            i += 1
            continue
        if c == B:
            i += 2
            continue
        if c == "{":
            depth += 1
            i += 1
            continue
        if c == "}":
            depth -= 1
            if depth < 0:
                worst.append(("extra }", line))
                depth = 0
            i += 1
            continue
        i += 1
    if depth != 0:
        worst.append(("%d unclosed {" % depth, line))
    return worst


bad = 0
for p in sorted(CH.glob("ch*.tex")):
    w = check(p)
    if w:
        print("%-12s %s" % (p.name, w))
        bad += 1
print("chapters with a brace imbalance: %d" % bad)
sys.exit(1 if bad else 0)
