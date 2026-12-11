#!/usr/bin/env python3
"""
Repair the two classes of LaTeX defect that the chapter writers introduced.

1. A mangled \\right. The writer's text carried the two characters "\\r",
   which were read as a carriage return, so "\\right" arrived as a line break
   followed by "ight". Every such arrival reads "\\night".

2. Commands the writers invented that the preamble does not define:
   \\one (the indicator function), \\canon (canonicalisation), and the
   single-letter macros \\A \\a \\M \\V \\L \\D \\T. The preamble
   already redefines several single letters for accents, so these cannot be
   defined by name; they are rewritten to calligraphic forms, which is what
   they were standing for.

3. \\mathbb applied to a letter the house style does not allow. The style
   permits \\RR \\QQ \\ZZ \\NN \\FF \\CC only; every other
   \\mathbb{E} becomes \\mathrm{E}.

The script is idempotent.
"""
import re
import sys
import pathlib

# a mangled \right arrives as the two characters "\\n" followed by "ight"
MANGLED = [
    (r"\\night(?![a-zA-Z])", r"\\right"),
    (r"\\nmid(?![a-zA-Z])", r"\\mid"),
]

# invented single-letter macros -> calligraphic or plain forms
LETTERS = {
    "A": r"\\mathcal{A}",
    "M": r"\\mathcal{M}",
    "V": r"\\mathcal{V}",
    "L": r"\\mathcal{L}",
    "D": r"\\mathcal{D}",
    "T": r"\\mathcal{T}",
}

ALLOWED_BB = set("RZNFC")


def fix_text(text):
    for pat, rep in MANGLED:
        text = re.sub(pat, rep, text)

    # \one( -> \mathbf{1}(
    text = re.sub(r"\\one(?![a-zA-Z])", r"\\mathbf{1}", text)
    # \canon -> \operatorname{canon}
    text = re.sub(r"\\canon(?![a-zA-Z])", r"\\operatorname{canon}", text)

    # \mathbb{E} -> \mathrm{E} for letters the style does not allow
    def bb(m):
        letter = m.group(1)
        if letter in ALLOWED_BB:
            return m.group(0)
        return r"\\mathrm{%s}" % letter
    text = re.sub(r"\\mathbb\{([A-Z])\}", bb, text)

    # the invented single letters, but not inside \text{...} or a command name
    for letter, rep in LETTERS.items():
        # only when the letter is used as a math symbol: followed by _ or {
        text = re.sub(r"\\" + letter + r"(?=[_\{])", rep, text)
        text = re.sub(r"\\" + letter + r"(?![a-zA-Z_\{])", rep, text)

    # \a as an artefact index -> a
    text = re.sub(r"\\a(?=[_])", "a", text)
    text = re.sub(r"\\a(?![a-zA-Z_])", "a", text)

    return text


def main():
    root = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else \
        pathlib.Path("/workspace/The-Bounded-Loop/source/chapters")
    changed = []
    for f in sorted(root.glob("ch*.tex")):
        text = f.read_text(encoding="utf-8")
        blocks = []

        def grab(m):
            blocks.append(m.group(0))
            return "\x01%d\x01" % (len(blocks) - 1)

        text = re.sub(r"\\begin\{(?:codeblock|verbatim)\}.*?\\end\{(?:codeblock|verbatim)\}",
                      grab, text, flags=re.S)
        out = fix_text(text)
        out = re.sub(r"\x01(\d+)\x01", lambda m: blocks[int(m.group(1))], out)
        if out != text:
            f.write_text(out, encoding="utf-8")
            changed.append(f.name)
    print("repaired:", ", ".join(changed) if changed else "(nothing)")


if __name__ == "__main__":
    main()
