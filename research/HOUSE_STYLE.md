# House style for "The Bounded Loop"

This file is the brief for every chapter of this book. Read it before writing.

## What the book is

A PhD-level monograph on recursive self-improvement (RSI) in AI models, and on
the safeguards that make an improvement loop **bounded, auditable and
reversible**. The author is Gerald Enrique Nelson Mc Kenzie; the imprint is
Tico Internet LLC; the edition is 2026 First Edition; the licence is Apache
License 2.0.

The thesis: recursive self-improvement is real and already happening in narrow
forms; it has been sold as unsafe; the safeguards that actually work are
**derived from the failure taxonomy** rather than listed as good practice; and
the scope in which a safety argument can be checked by anyone is **open
models** --- models whose training data, training code and weights are
published.

## The scope, stated precisely, and never overstated

The book's claim is about **auditability**, not about the unsafety of closed
models. A closed model may be perfectly well behaved. The claim is that a
safety argument which nobody outside the lab can check is not a safety
argument. Write it that way every time. Never write that closed models are
unsafe, and never write that open models are safe.

## The register

Real mathematics inline, explained from first principles. The reader is a
competent engineer or a graduate student, not a specialist in AI safety.
Every concept is defined when it is used. Never assume the reader knows what
a fixed point is, what Goodhart's law says, what model collapse is, what
"openness" means, what a hash chain is, or why a verifier must be outside the
loop.

Write in the third person, in the present tense, and in the indicative. Prefer
the concrete noun to the abstract one. Prefer the equation to the paraphrase.
Where the evidence does not settle a question, say so in the text and do not
smooth it over.

Length: **1,700 to 2,100 words** per chapter, not counting the equations and
the tables. That is roughly seven and a half pages at this trim.

## LaTeX: what is available

The preamble is `source/preamble.tex`. Read it. The macros you may use are
defined there. The important ones:

    \code{...}        text in the code face, breaking anywhere
    \RR \QQ \ZZ \NN \FF \CC      the usual number fields
    \norm{...}        double bars
    \Tr \tr \dd \eps \pp
    \Prob \Adv \negl   (if defined in your preamble; check before use)
    \idx{...}         an index entry
    \figref{...} \tabref{...}
    \qedsym           the end-of-proof square (use it in a proof)
    \setminusop \tboxplus \xorop

Do NOT use `\square`: the math font does not carry it and it will typeset as
a missing glyph. Do NOT use `\mathbb` for anything other than the letters
above. Do NOT use `amssymb`. Do NOT use `\Re`, `\square`, `\oplus`,
`\setminus` or `\boxplus` in an equation: the math font does not carry
them. Use `\operatorname{Tr}`, `\qedsym`, `\tboxplus`,
`\setminusop`, `\mathbf{1}` and `\two`.

Environments available: `takeaway`, `mythbox`, `deeper`, `seamnote`,
`notice`, `theorem`, `proof`, `keytakeaways`, `commonmyths`,
`codeblock`, `itemize`, `enumerate`, `description`, `table`,
`figure`.

## Chapter files

One file per chapter: `source/chapters/chNN.tex`, where NN is the two-digit
number in the outline. The file begins with `\chapter{Title}` followed
immediately by `\label{ch:NN}` where NN is the two-digit chapter number.
The `\part{...}` command goes in the FIRST chapter file of each part and
nowhere else.

A chapter ends with either a `keytakeaways` block or a `commonmyths` block.
Use `keytakeaways` for a chapter that teaches something, and `commonmyths`
for a chapter that corrects something. A chapter that both teaches and
corrects may carry both.

## Figures and tables

Figures are supplied by the build. To place one, use exactly this form, with
the caption text given to you:

    \begin{figure}[H]
    \centering
    \includegraphics[width=\textwidth]{../figures/fig_NAME.pdf}
    \caption{CAPTION TEXT}
    \label{fig:NAME}
    \end{figure}

Only use figure names that are given to you in your brief. Never invent a
figure name.

For a table, use the pattern below and keep the column count small. Use `P`
columns (a ragged-right prose column) so that narrow columns do not break
words, and set `\hyphenpenalty=10000` inside every cell.

    \begin{table}[H]
    \centering
    \caption{CAPTION TEXT}
    \label{tab:NAME}
    \begin{tabularx}{\textwidth}{@{}l P{3.0in}@{}}
    \toprule
    HEAD & HEAD \\
    \midrule
    a & b \\
    \bottomrule
    \end{tabularx}
    \end{table}

If a table has more than four columns, it will not fit. Use two or three.

## Citations

Cite by identifier in the running text, for example "arXiv:2505.22954" or
"Nature 648, 312-319 (2025)". Never write a citation you have not verified.
The verified identifiers are in `research/source_ledger.md`. If you need an
identifier that is not in the ledger, mark it **UNVERIFIED** in the text and
move on; do not guess a number, a date, or a DOI. A short list of the
identifiers you may use appears in your own brief.

Facts are current as of 11 December 2026. Date-stamp anything that moves.

## The corrections below are verified. Do not write the superseded version.

1. **AlphaTensor's Nature paper** is *"Discovering faster matrix multiplication
   algorithms with reinforcement learning"*, **Nature 610, 47-53**, published
   5 October 2022, **DOI 10.1038/s41586-022-05172-4**. It is NOT *"Discovering
   novel algorithms with reinforcement learning"* (that title, Nature 603, and
   the DOI 10.1038/s41586-022-05296-3 all fail to resolve --- do not print
   them).
2. **Bostrom's *Superintelligence* carries no DOI.** doi.org returns 404 for
   10.1093/oso/9780199838383.001.0001. Cite it as: Bostrom, N.
   *Superintelligence: Paths, Dangers, Strategies*. Oxford University Press,
   2014, 328 pp.
3. **Hutter's *Universal Artificial Intelligence* carries no DOI.** Cite it as:
   Hutter, M. *Universal Artificial Intelligence: Sequential Decisions Based on
   Algorithmic Probability*. Springer, Texts in Theoretical Computer Science,
   2005, ISBN 3-540-22139-x.
4. **Legg and Hutter's journal issue is 17(4), 391-444, 2007**, not 17(1).
   The DOI 10.1007/s11023-007-9079-x resolves and is correct.
5. **The open-model classes come from the Model Openness Framework** (White
   et al., arXiv:2403.13784) and its January 2025 specification, Table 1: Class
   I *Open Science Model*, Class II *Open Tooling Model*, Class III *Open
   Model*, cumulative in that order. Class III publishes the architecture, the
   final parameters, a technical report or research paper, the evaluation
   results, the model card, the data card and optional sample outputs. Class II
   adds the training, validation and testing code, the inference code, the
   evaluation code, the evaluation data and the supporting libraries and tools.
   Class I adds the research paper, the datasets, the data preprocessing code
   and the intermediate model parameters. Weights are therefore a Class III
   component, training code a Class II component and training data a Class I
   component. Use the capitalisation as given.
6. **Raji et al. (arXiv:2111.15366) is a position paper**, *AI and the
   Everything in the Whole Wide World Benchmark* (NeurIPS 2021 Datasets and
   Benchmarks track). The string "REPRODUCE" does not occur anywhere in the
   paper, and the paper contains no publication checklist: it argues that a
   benchmark presented as a measure of general capability lacks construct
   validity, and recommends test suites, system output analysis, ablation
   testing and the analysis of model properties orthogonal to the outputs in
   its place. Never call it the REPRODUCE benchmark and never attribute a
   component list to it.
7. **Shumailov et al. is Nature 631, 755-759 (24 July 2024)**, DOI
   10.1038/s41586-024-07566-y. The collapse result is about training on
   recursively generated data, and it is not a claim that all self-training
   collapses.
8. **FunSearch is Nature 625, 468-475 (14 December 2023)**, DOI
   10.1038/s41586-023-06924-6. The learned-program result is in mathematics;
   the AlphaEvolve peer-reviewed result is Nature 648, 312-319 (22 October
   2025), DOI 10.1038/s41586-025-09761-x.
9. **The mathematics font is Fira Math**, and it lacks two glyphs the
   book would otherwise use: `\bot` (U+22A5) and `\wedge` (U+22C0). Each
   renders as a missing character in the PDF. Use `\varnothing` (U+2205) and
   `\land` (U+2227), both of which the font carries. `\bigcirc` (U+2A00) is
   missing for the same reason; write the circle explicitly if it is needed.
10. **Silver et al. on self-play** is *Science* 362, 1140-1144 (2018), DOI
   10.1126/science.aar6404. The full text is paywalled; cite the registry
   record and do not attribute a specific number to it that you have not read.
11. **Moschovakis's account of the second recursion theorem** is *The Bulletin
    of Symbolic Logic* 16(2), 189-239 (June 2010), DOI 10.2178/bsl/1286889124.
    Kleene's original 1938 paper in the *Journal of Symbolic Logic* 3(2) is
    reached in this book **through Moschovakis**, and its own identifier is
    not printed.
12. **Kleene's *Introduction to Metamathematics*** is North-Holland and
    D. Van Nostrand, 1952. Cite it by that imprint; it carries no DOI.

## Things not to do

- Do not write production notes about how the book was built. The reader is
  not interested.
- Do not mention any AI system, model, or tool by the name of the product
  that ships it.
- Do not say "obviously", "clearly", or "it is easy to see".
- Do not claim that the safeguards make the loop safe in the strong sense.
  They make it **bounded, auditable and reversible**. That distinction is the
  book's honest limit and it must survive every chapter.
- Do not claim that the reference implementation is production-ready. It is
  written in interpreted Python so that it can be read against the standard
  line by line.
- Do not reference another chapter with `\ref` unless the label is given to
  you in your brief. Every `\ref` you write must resolve, or the build fails
  the undefined-reference check.
- Do not write the words "this chapter has not been written yet". You are
  writing the chapter.
