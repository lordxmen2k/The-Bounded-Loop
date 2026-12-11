#!/usr/bin/env python3
"""
Check every table in the manuscript: the number of columns declared by
the column specification must match the number of cells in every row.

A row with too many cells produces the LaTeX errors Extra alignment tab has
been changed to cr and Misplaced noalign, which LaTeX reports without the
file or the line they came from. This finds them instead.

The column count is read from the column specification itself --- the
argument that follows the width in \\begin{tabularx}{width}{spec} --- and the
body is everything between that specification and the end of the
environment, so that a \\bottomrule is a rule and not an empty row.

Usage:  python3 build/check_tables.py
"""
import pathlib
import re
import sys

B = chr(92)
ROWEND = B + B
CH = pathlib.Path(__file__).resolve().parent.parent / "source" / "chapters"

ENV = re.compile(re.escape(B) + r"begin\{(tabularx|tabular|longtable)\}(.*?)"
                 + re.escape(B) + r"end\{\1\}", re.S)
RULES = re.compile(re.escape(B) + re.escape(B)
                   + r"(toprule|midrule|bottomrule|hline|cline\{[^}]*\})")
MCOL = re.compile(re.escape(B) + re.escape(B) + r"multicolumn\{\d+\}")


def column_spec(spec):
    """The column specification is the last brace group of the table head."""
    depth = 0
    start = None
    last = None
    for i, ch in enumerate(spec):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                last = (start, i + 1)
    if last is None:
        return None
    return spec[last[0]:last[1]]


def spec_columns(spec):
    body = column_spec(spec)
    if body is None:
        return None
    body = body[1:-1].replace("@{", " ").replace("@}", " ")
    n = 0
    for c in body:
        if c in "lrcXYPC":
            n += 1
    return n


def split_rows(body):
    body = RULES.sub("", body)
    body = MCOL.sub("MC", body)
    rows = []
    cur = []
    depth = 0
    i = 0
    while i < len(body):
        if body.startswith(ROWEND, i) and depth == 0:
            rows.append("".join(cur))
            cur = []
            i += 2
            continue
        ch = body[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        cur.append(ch)
        i += 1
    if cur:
        rows.append("".join(cur))
    return rows


def cells(row):
    depth = 0
    n = 1
    for ch in row:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        elif ch == "&" and depth == 0:
            n += 1
    return n


bad = 0
for path in sorted(CH.glob("ch*.tex")):
    text = path.read_text(encoding="utf-8")
    for m in ENV.finditer(text):
        kind = m.group(1)
        whole = m.group(0)
        head_end = whole.find(re.escape(B) + re.escape(B) + "end{" + kind)
        if head_end < 0:
            continue
        head = whole[:head_end]
        cols = spec_columns(head)
        if cols is None:
            continue
        spec = column_spec(head)
        body = whole[whole.find(spec) + len(spec):head_end]
        line = text.count(chr(10), 0, m.start()) + 1
        for r, row in enumerate(split_rows(body)):
            if not row.strip():
                continue
            n = cells(row)
            if n != cols:
                print("%s line %d: %d columns declared, row %d has %d"
                      % (path.name, line, cols, r + 1, n))
                bad += 1
print("mismatched rows: %d" % bad)
sys.exit(1 if bad else 0)
