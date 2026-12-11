#!/usr/bin/env python3
"""
Self-test for the three manuscript checkers.

Two of the three checkers had real defects during the writing of this book.
The escape scanner never left inline math after the first dollar sign, so it
missed every text-mode underscore that followed an inline expression. The
table checker read the column count from the wrong argument and treated a
bottomrule as an empty row. Both were repaired rather than worked around,
and this file exists so that the repairs are checked and not merely asserted.

Run:  python3 build/test_checkers.py
"""
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
FAILURES = []
B = chr(92)


def check(name, ok, detail=""):
    print("[%s] %s%s" % ("ok" if ok else "FAIL", name,
                         "" if ok else "   " + detail))
    if not ok:
        FAILURES.append(name)


def load(name):
    """Import a checker as a module without running its main block."""
    src = (HERE / name).read_text(encoding="utf-8")
    src = src.replace(
        'CH = pathlib.Path(__file__).resolve().parent.parent / "source" / "chapters"',
        'CH = pathlib.Path("source/chapters")')
    for marker in ("bad = 0", "do_fix = "):
        if marker in src:
            src = src.split(marker)[0]
            break
    ns = {}
    exec(compile(src, name, "exec"), ns)
    return ns


# ---------------------------------------------------------------- escapes --
_esc = load("check_escapes.py")


def escapes(text):
    return len(_esc["scan"](text))


check("escape: a plain text underscore is a defect",
      escapes("the file is called a_b.tex") == 1)
check("escape: an underscore inside inline math is not",
      escapes("the value $x_1$ is written down") == 0)
check("escape: math mode ends at the closing dollar",
      escapes("$x_1$ and then a_b in the text") == 1)
check("escape: an escaped underscore is not a defect",
      escapes("the name a" + B + "_b is written with a backslash") == 0)
check("escape: a label argument is never typeset",
      escapes(B + "label{fig:one_two}") == 0)
check("escape: a figure reference argument is never typeset",
      escapes(B + "figref{fig:one_two}") == 0)
check("escape: a caption is typeset",
      escapes(B + "caption{the file a_b}") == 1)
check("escape: a display environment is entered and left",
      escapes(B + "begin{equation}a_b" + B + "end{equation}") == 0)
check("escape: text after a display environment is scanned again",
      escapes(B + "begin{equation}a_b" + B + "end{equation} c_d") == 1)

# ----------------------------------------------------------------- braces --
_br = load("check_braces.py")
brace_check = _br["check"]

with tempfile.TemporaryDirectory() as tmp:
    good = pathlib.Path(tmp) / "good.tex"
    good.write_text("a {b} c\n", encoding="utf-8")
    bad = pathlib.Path(tmp) / "bad.tex"
    bad.write_text("a {b c\n", encoding="utf-8")
    check("braces: a balanced chapter is balanced", not brace_check(good))
    check("braces: an unbalanced chapter is caught", bool(brace_check(bad)))

# ----------------------------------------------------------------- tables --
_tab = load("check_tables.py")
spec_columns = _tab["spec_columns"]
split_rows = _tab["split_rows"]
cells = _tab["cells"]

check("tables: the column count comes from the column specification",
      spec_columns("{@{}P{1in} P{1in}@{}}") == 2)
check("tables: a row of two cells counts two", cells("A & B") == 2)
check("tables: a row of three cells counts three", cells("A & B & C") == 3)
_body = ("A & B " + B + B + "\n" + B + "bottomrule\n" + "C & D " + B + B + "\n")
_rows = [r for r in split_rows(_body) if r.strip()]
check("tables: a bottomrule is a rule and not an empty row", len(_rows) == 2)
check("tables: a row with too many cells is detected",
      cells("A & B & C") > spec_columns("{@{}P{1in} P{1in}@{}}"))

print("")
if FAILURES:
    print("CHECKERS: %d of the checks FAILED" % len(FAILURES))
    for name in FAILURES:
        print("   - %s" % name)
    sys.exit(1)
print("CHECKERS: all checks passed")
