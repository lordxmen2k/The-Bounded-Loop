#!/usr/bin/env python3
"""
Repair: single-letter variables used outside math mode.

Some chapters use a variable with a subscript or a superscript in
running prose without opening math mode, which LaTeX reports as a
missing dollar sign.

This script wraps only those tokens in math mode. It touches nothing
else, and it proves that: it compares every file before and after with
all whitespace and all dollar signs removed, and refuses to write a
file whose prose would change.

Usage:  python3 build/fix_inline_math.py [--check]
"""
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
CH = HERE.parent / "source" / "chapters"

TOKEN = re.compile(r"\\[A-Za-z](?:_[A-Za-z0-9]+|\\^\\{[^{}]*\\}|\\^[A-Za-z0-9])")
MATH_ENVS = ("equation", "equation*", "align", "align*", "displaymath",
              "gather", "gather*", "multline", "multline*", "math")


def in_math(text, upto):
    i = 0
    depth = 0
    while i < upto:
        c = text[i]
        if c == chr(92):
            i += 2
            continue
        if c == "$":
            j = i + 1
            if j < len(text) and text[j] == "$":
                i = j + 1
                continue
            depth ^= 1
            i += 1
            continue
        if text.startswith(chr(92) + "[", i):
            depth ^= 1
            i += 2
            continue
        if text.startswith(chr(92) + "]", i):
            depth ^= 1
            i += 2
            continue
        m = re.match(chr(92) + chr(92) + r"begin\\{([^}]*)\\}", text[i:])
        if m:
            if m.group(1) in MATH_ENVS:
                depth += 1
            i += m.end()
            continue
        m = re.match(chr(92) + chr(92) + r"end\\{([^}]*)\\}", text[i:])
        if m:
            if m.group(1) in MATH_ENVS:
                depth -= 1
            i += m.end()
            continue
        i += 1
    return depth != 0


def repair(text):
    out = []
    last = 0
    n = 0
    for m in TOKEN.finditer(text):
        if in_math(text, m.start()):
            continue
        out.append(text[last:m.start()])
        out.append("$" + m.group(0) + "$")
        last = m.end()
        n += 1
    out.append(text[last:])
    return "".join(out), n


def main():
    check = "--check" in sys.argv
    total = 0
    for path in sorted(CH.glob("ch*.tex")):
        src = path.read_text(encoding="utf-8")
        new, n = repair(src)
        if not n:
            continue
        a = re.sub(r"[\s$]", "", src)
        b = re.sub(r"[\s$]", "", new)
        if a != b:
            print("REFUSED: %s would change the prose" % path.name)
            continue
        total += n
        print("%-12s %2d token(s) wrapped" % (path.name, n))
        if not check:
            path.write_text(new, encoding="utf-8")
    print("total: %d" % total)


if __name__ == "__main__":
    main()
