#!/usr/bin/env python3
"""Find underscores used outside math mode.

An underscore in text mode is a math subscript and produces Missing dollar
inserted. In the code face it must be written as a backslash underscore,
because the code face is a text face.

An underscore inside an argument LaTeX never typesets -- a file name, a
label, a reference, an index entry -- is not a defect and is not reported.
An underscore inside a caption, or any other typeset argument, is.

The scan runs forward over the file once, so a display-math environment is
entered at its \\begin and left at its \\end, and \\[\\ldots\\] is
entered and left, and the argument stack is known at every position.

Usage:  python3 build/check_escapes.py [--fix]
"""
import pathlib
import re
import sys

B = chr(92)
CH = pathlib.Path(__file__).resolve().parent.parent / "source" / "chapters"
MATH_ENVS = ("equation", "equation*", "align", "align*", "displaymath",
              "verbatim", "codeblock", "Verbatim",
              "gather", "gather*", "multline", "multline*", "math")

# arguments LaTeX does not typeset, so an underscore in them is harmless
NO_TYPESET = ("label", "ref", "figref", "tabref", "idx", "index",
              "includegraphics", "url", "href", "cite", "input", "include",
              "includeonly", "verb")


def scan(text):
    """Return the set of positions where an underscore is a defect."""
    bad = set()
    math = 0            # depth of display math
    inline = 0          # 1 when inside $...$
    arg_stack = []      # True if the enclosing argument is never typeset
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c == B:
            m = re.match(re.escape(B) + r"(begin|end)\{([^}]*)\}", text[i:])
            if m:
                if m.group(2) in MATH_ENVS:
                    math += 1 if m.group(1) == "begin" else -1
                i += m.end()
                continue
            if text.startswith(B + "[", i):
                math += 1
                i += 2
                continue
            if text.startswith(B + "]", i):
                math -= 1
                i += 2
                continue
            if text.startswith(B + "(", i):
                math += 1
                i += 2
                continue
            if text.startswith(B + ")", i):
                math -= 1
                i += 2
                continue
            if text.startswith(B + B, i):
                i += 2
                continue
            if text.startswith(B + "$", i):
                # an escaped dollar is a literal dollar, not a delimiter
                i += 2
                continue
            # a control word: \name, optionally starred, optionally followed
            # by a brace argument
            m = re.match(re.escape(B) + r"([a-zA-Z@]+\*?)", text[i:])
            if m:
                name = m.group(1).rstrip("*")
                j = i + m.end()
                if j < n and text[j] == "[":
                    # an optional argument: skip it, it may contain braces
                    depth = 0
                    while j < n:
                        if text[j] == "[":
                            depth += 1
                        elif text[j] == "]":
                            depth -= 1
                            if depth == 0:
                                j += 1
                                break
                        j += 1
                if j < n and text[j] == "{":
                    arg_stack.append(name in NO_TYPESET)
                i = j if j < n and text[j] == "{" else i + m.end()
                if i < n and text[i] == "{":
                    i += 1
                continue
            i += 1
            continue
        if c == "$":
            if text.startswith(B + B + "$", i):
                math += 1
                i += 3
                continue
            if text.startswith(B + B, i):
                i += 2
                continue
            if text.startswith("$" + B + "$", i):
                math += 1
                i += 3
                continue
            if text.startswith("$" + B + B, i):
                i += 3
                continue
            if math == 0:
                # a plain dollar toggles inline math
                inline = 1 - inline
            i += 1
            continue
        if c == "{":
            arg_stack.append(False)
            i += 1
            continue
        if c == "}":
            if arg_stack:
                arg_stack.pop()
            i += 1
            continue
        if c == "_":
            if math == 0 and inline == 0 and not (arg_stack and arg_stack[-1]):
                if not (i and text[i-1] == B):
                    bad.add(i)
            i += 1
            continue
        i += 1
    return bad


def fix(text):
    bad = scan(text)
    if not bad:
        return text, 0
    out = []
    last = 0
    for i in sorted(bad):
        out.append(text[last:i])
        out.append(B + "_")
        last = i + 1
    out.append(text[last:])
    return "".join(out), len(bad)


do_fix = "--fix" in sys.argv
total = 0
for path in sorted(CH.glob("ch*.tex")):
    src = path.read_text(encoding="utf-8")
    new, n = fix(src)
    if not n:
        continue
    total += n
    print("%-12s %3d underscore(s)" % (path.name, n))
    if do_fix:
        path.write_text(new, encoding="utf-8")
print("total: %d" % total)
