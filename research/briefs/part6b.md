# Brief — Part VI, chapters 33-38 (rewrite)

Write **6 chapters** of "The Bounded Loop". You own exactly these files and
no others:

  - source/chapters/ch33.tex
  - source/chapters/ch34.tex
  - source/chapters/ch35.tex
  - source/chapters/ch36.tex
  - source/chapters/ch37.tex
  - source/chapters/ch38.tex

**Do not edit any other file in the repository.** Chapters 31 and 32 are
already written and verified; chapters 1-30 and 39-44 are written by other
writers. The build reads all of them at once.

## Read these first

1. `research/HOUSE_STYLE.md` — the register, the LaTeX rules, the eleven
   verified corrections. Binding.
2. `research/IDENTIFIERS.md` — the only identifiers you may cite. If you
   need one that is not there, mark it **UNVERIFIED** in your notes and do
   not print it. Never invent a number, a date or a DOI.
3. `research/briefs/part6.md` — the argument each chapter must make.
4. `source/preamble.tex` — the macros and environments available.
5. `source/chapters/ch30.tex` — the failure taxonomy, including the
   second table `tab:30-construction`. Your chapters are the right-hand
   column of it.
6. `source/chapters/ch31.tex` and `source/chapters/ch32.tex` — the two
   Part VI chapters that already exist. Match their voice, their depth and
   their structure. Do not repeat their argument.

## What each chapter must do

- **ch33 "Capability Separation"** — the improver runs with no write access
  to the verifier, the objective, the budget, the halt controller, the log
  or its own sandbox definition; one narrow channel, the candidate
  workspace. Place `fig_capability`.
- **ch34 "The Invariant Set"** — checks written against the task rather
  than the score, held out from the loop, required to hold across every
  rewrite.
- **ch35 "The Bounded Loop"** — iteration, time and token budgets; the
  improvement threshold below which the loop halts and reports convergence;
  halting against being halted. Place `fig_bounded_loop`.
- **ch36 "Reversibility and Blast Radius"** — every candidate checkpointed;
  the best known-good candidate retained; the loop commits to a candidate
  set and never to a deployment. Place `fig_reversible`.
- **ch37 "Monitoring Drift, and the Audit Trail"** — a fixed reference and
  a fixed rubric checked every round, with a drift alarm that stops the
  loop; the append-only, hash-chained record that lets a third party
  replay the run. Place `fig_audit_chain`.
- **ch38 "What the Safeguards Do and Do Not Buy"** — they make a loop
  bounded, auditable and reversible; they do not make it safe in the strong
  sense, and no set of safeguards does, because the objective is supplied
  by the designer while the loop's competence grows. This is the honest
  limit of the book and it must be stated without hedging.

Part VI opens in ch31. Do **not** repeat `\part{The Safeguards}`.

## Figures

Place these and no others. The captions are fixed and must match
`build/FIGURES.md` exactly:

  - fig_capability  — The capability boundary: what the improver can reach and what it cannot
  - fig_bounded_loop — The bounded loop: budgets, the improvement threshold, and convergence
  - fig_reversible  — Reversibility: checkpoints, the retained candidate, and rollback
  - fig_audit_chain — The hash-chained audit trail, and what a third party can replay

The include block is exactly this shape, with the underscore escaped:

\begin{figure}[H]
\centering
\includegraphics[width=\textwidth]{../figures/fig\_capability.pdf}
\caption{The capability boundary: what the improver can reach and what it cannot}
\label{fig:capability}
\end{figure}

## Two traps that broke the previous attempt — read this twice

**1. Every mathematical expression must be inside `$...$`.** The previous
writer omitted the dollar signs, and the result was a chapter that would
not compile. This is wrong:

    Let \C be the space of candidates ... \mathcal{V} : C \to \RR^{m+1}
    ... together with \m check results ... at time \t_0 ...

This is right:

    Let $C$ be the space of candidates ... $\mathcal{V} : C \to \RR^{m+1}$
    ... together with $m$ check results ... at time $t_0$ ...

Every symbol, every subscript, every operator, every `\mathcal`,
`\operatorname`, `\RR`, `\m`, `\J(c)`, `\t_0`, `\H`, `a_0`
belongs inside math mode. Subscripts like `a_0` and `t_0` are only legal
inside math mode. Use `$\{a_1, \ldots, a_n\}` for a set, never a bare
`{...}`.

**2. Every LaTeX command needs its backslash.** The previous writer's text
lost the backslash on `\begin`, `\centering`, `\includegraphics`,
`\caption`, `\label` and `\end`, and in one place a backslash was
replaced by a control character so that `\begin{figure}` arrived as a
backspace followed by `egin{figure}`. Write the commands with their
backslashes and check for it before you finish.

Run this scan after you write, and fix anything it reports:

    cd /workspace/The-Bounded-Loop && python3 - <<'PY'
    import pathlib
    CMDS = ("begin{", "end{", "centering", "includegraphics", "caption{", "label{",
            "ref{", "item", "section{", "subsection{", "chapter{", "part{", "textbf{",
            "emph{", "texttt{", "figure{", "table{", "tabular", "toprule", "midrule",
            "bottomrule", "input{", "clearpage", "newpage", "noindent")
    for f in sorted(pathlib.Path("source").rglob("*.tex")):
        for i, line in enumerate(f.read_text(encoding="utf-8").split("\n"), 1):
            s = line.strip()
            if s and not s.startswith("%") and not s.startswith("\\") and s.startswith(CMDS):
                print(f, i, repr(line))
    PY

## House rules

- 1,700-2,100 prose words per chapter, excluding display maths and tables.
- `\label{ch:33}` on the chapter, `\label{sec:33-slug}` on each section.
  Every label in the book is unique; do not reuse a slug.
- End each chapter with a `keytakeaways` or `commonmyths` block.
- US spelling. The book says **program**, not programme.
- No "obviously", "clearly", "it is easy to see", "it is well known".
- The claim of this book is about **auditability**: that a safety argument
  nobody outside can check is not a safety argument. Never claim that
  closed models are unsafe, and never claim that open models are safe.
- The Model Openness Framework ladder, exactly: **weights are a Class III
  component, training code is Class II, training data is Class I.** A
  release that publishes data, code and weights is a Class I Open Science
  Model, not a Class III Open Model.
- arXiv:2111.15366 is a **position paper** on benchmark construct validity.
  It contains no publication checklist. Never attribute a component list to
  it, and never call it the REPRODUCE benchmark.

## Verify before you finish

1. `python3 build/check_escapes.py` — zero findings for your six files.
2. `python3 build/check_braces.py` — zero chapters imbalanced.
3. `python3 build/check_tables.py` — zero mismatched rows.
4. Compile your six chapters once, standalone, in a scratch directory
   outside `source/`, with the book's preamble. You want 0 errors, 0
   missing characters and 0 overfull boxes above 25pt. Do not spend more
   than one attempt on scratch experiments; write correct LaTeX the first
   time.

Report the word count of each chapter, what the three checkers said, and
any identifier you wanted and could not print.
