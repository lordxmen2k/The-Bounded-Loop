#!/usr/bin/env python3
"""
Restore backslashes that were dropped from LaTeX commands.

The defect: a command written without its leading backslash, e.g. "in" for
"\\in", "to" for "\\to", "sim" for "\\sim". LaTeX then typesets the
word as a product of italic letters, which looks almost right and is wrong.

The fixer works only inside math mode --- inline $...$, display \[...\], and
the equation, align, gather and aligned environments --- and it masks the
arguments of text-bearing commands first, so a word inside \\text{...} is
never altered. It is idempotent.
"""
import re
import sys
import pathlib

COMMANDS = """
longrightarrow longleftarrow longleftrightarrow leftarrow rightarrow
leftrightarrow Rightarrow Leftarrow Longrightarrow Llongleftarrow
mapsto hookrightarrowhookrightarrow hookleftarrow
mathcal mathbf mathrm mathit mathsf mathtt mathbb mathfrak boldsymbol bm
subseteq supseteq subset supset setminus sqsubseteq sqsupseteq
langle rangle lceil rceil lfloor rfloor vert Vert lVert rVert
qquad quad hfill hskip thinspace medspace
alpha beta gamma delta epsilon varepsilon zeta eta theta vartheta iota kappa
lambda mu nu xi pi varpi rho varrho sigma varsigma tau upsilon phi varphi chi psi omega
Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega
frac dfrac tfrac cfrac binom choose genfrac sqrt
sum prod int oint bigcup bigcap lim limsup liminf
log exp min max inf sup det gcd arg dim ker hom Pr
sim simeq approx cong equiv propto mid parallel perp doteq asymp
le leq ge geq neq ne ll gg prec succ preceq succeq subsetneq
in notin ni owns
times div pm mp cdot cdots ldots vdots ddots dots
oplus otimes odot ominus circ bullet ast star
wedge vee land lor neg lnot
gets cup cap to
sim simeq approx cong equiv propto
infty partial nabla forall exists nexists
emptyset varnothing aleph
lambda sigma tau nu xi psi omega zeta ell
ldots cdots dots dotsc dotsb dotsm
left right big Big biggBigg
textbf textit textrm texttt textnormal mathrm operatorname
mathbf mathsf mathtt mathcal mathbb mathfrak boldsymbol
prime hat tilde bar vec dot ddot overline underline
widehat widetilde overrightarrow
boxed fbox phantom hphantom vphantom
nonumber notag displaystyle textstyle scriptstyle
hspace vspace
sin cos tan sinh cosh tanh arcsin arccos arctan
deg hom mod
"""
CMDSET = sorted(set(COMMANDS.split()), key=len, reverse=True)

ARG_TEXT = re.compile(
    r"\\(?:text|textbf|textit|textrm|texttt|textnormal|operatorname|mathrm"
    r"|mathbf|mathsf|mathtt|mathcal|mathbb|mathfrak|boldsymbol|bm|mbox"
    r"|label|ref|index|idx|cite|url|href|include|includegraphics"
    r"|caption|footnote|emph|symbol|stackrel|overset|underset"
    r"|binom|choose|genfrac|frac|sqrt|begin|end|"
    r"textsuperscript|textsubscript|uppercase|lowercase|"
    r"newenvironment|newcommand|renewcommand|DeclareMathOperator"
    r")\*\{[^{}]*\}")

MATH_SPAN = re.compile(
    r"\$\$[^$]*\$\$"
    r"|\$[^$]*\$"
    r"|\\\([^)]*?\\\)"
    r"|\\\[[^\]]*?\\\]"
    r"|\\begin\{equation\*?\}.*?\\end\{equation\*?\}"
    r"|\\begin\{align\*?\}.*?\\end\{align\*?\}"
    r"|\\begin\{gather\*?\}.*?\\end\{gather\*?\}"
    r"|\\begin\{multline\*?\}.*?\\end\{multline\*?\}"
    r"|\\begin\{aligned\}.*?\\end\{aligned\}"
    r"|\\begin\{split\}.*?\\end\{split\}",
    re.S)


def fix_math_span(seg):
    masked = []

    def repl(m):
        masked.append(m.group(0))
        return "\x00%d\x00" % (len(masked) - 1)

    work = ARG_TEXT.sub(repl, seg)
    for c in CMDSET:
        work = re.sub(r"(?<![a-zA-Z\\])" + re.escape(c) + r"(?![a-zA-Z])",
                      lambda m, c=c: "\\" + m.group(0), work)
    work = re.sub(r"\x00(\d+)\x00", lambda m: masked[int(m.group(1))], work)
    return work


def fix_file(path):
    text = path.read_text(encoding="utf-8")
    blocks = []

    def grab(m):
        blocks.append(m.group(0))
        return "\x01%d\x01" % (len(blocks) - 1)

    text = re.sub(r"\\begin\{(?:codeblock|verbatim)\}.*?\\end\{(?:codeblock|verbatim)\}",
                  grab, text, flags=re.S)
    out = MATH_SPAN.sub(lambda m: fix_math_span(m.group(0)), text)
    out = re.sub(r"\x01(\d+)\x01", lambda m: blocks[int(m.group(1))], out)
    if out != text:
        path.write_text(out, encoding="utf-8")
        return True
    return False


def main():
    root = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else \
        pathlib.Path("/workspace/The-Bounded-Loop/source/chapters")
    changed = []
    for f in sorted(root.glob("ch*.tex")):
        if fix_file(f):
            changed.append(f.name)
    print("fixed:", ", ".join(changed) if changed else "(nothing)")


if __name__ == "__main__":
    main()
