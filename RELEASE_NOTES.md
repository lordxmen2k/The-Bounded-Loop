# Release notes — The Bounded Loop, v1.0.0

**Gerald Enrique Nelson Mc Kenzie — Tico Internet LLC — 2026 First Edition**
DOI `10.5281/zenodo.25080747` · Apache License 2.0

## What this release contains

- **The book.** `output/The-Bounded-Loop.pdf` — the monograph, with the covers
  bound in.
- **The sources.** Everything under `source/`, typeset with XeLaTeX.
  `./build.sh` rebuilds the PDF and converges on the page count.
- **The reference implementation.** `code/bounded_loop.py`, one file, no
  third-party dependencies, end to end: data, model, training, evaluation, the
  self-improvement loop, the safeguards and the audit log.
- **The research ledger.** `research/source_ledger.md`, which records the
  status of every identifier check: twenty-six verified rows and eight works
  whose identifiers could not be confirmed and are therefore not printed.

## The argument the book makes

A self-improvement loop can be made **bounded, auditable and reversible**: a
fixed verifier the loop may read and may never write, a budget it cannot
raise, an invariant set written against the task rather than against the
score and held out from the loop, a checkpoint to roll back to, and an
append-only hash-chained record of every iteration.

What cannot be obtained is safety in the strong sense, and the book says so
where a reader would expect it to say otherwise, because the loop's competence
grows while the objective stays where the designer put it.

The safeguards can only be checked by somebody outside the organisation
running the loop, which requires the model underneath it to be inspectable. So
the book is about **open models** — those whose training data, training code
and weights are published. For models that withhold those, no claim about a
self-improvement loop built on one is checkable by anyone outside the provider.
That is a statement about auditability, not about the safety of any particular
closed model.

## What was verified

| What | How |
|---|---|
| Every identifier | Checked against a primary record; status recorded per domain in `research/` |
| The build | `build/verify.py` — 11 checks against the finished PDF |
| The figures | Every one computed by `build/make_figures.py`; no screenshots |
| The implementation | `code/tests/` — the acceptance suite, the regression suite with one check per adversarial finding, and an independent oracle |

## Revision history

| Revision | Date | Change |
|---|---|---|
| v1.0.0 | 11 December 2026 | First release. |
| v1.0.0, rev. 1 | 11 December 2026 | **The cover artwork was replaced.** The first plate was composed from the vocabulary of the previous title in the series — the bound seal, the lattice of nodes, the converging rays — and read as the same cover on the shelf. The second plate was recomposed for this title and still read as a plate of the same family: flat marks on a dark ground with a single amber accent. Both were withdrawn before the DOI was published. The covers now carry a picture made for this title alone: a luminous loop stopped dead by a bound on the front, and the record of the loop on the back. The full history, including the provenance and the checksums of both images, is in `research/cover_draw.json`. **The text of the book is unchanged** — same chapters, same pagination, same figures, same page count. |

## Known gaps, stated by the book itself

The manuscript is written from the ledger, and the ledger records what could
not be verified. Eight works are real and their arguments are used, but no
identifier for them could be confirmed against a primary record, so **none of
their identifiers appears in the manuscript**: Kleene's 1938 note on recursive
functions; the 1995 Bohr-atomizer paper of Hofstadter and Anderson; the two
1988 papers of Omohundro; the 2018 open-endedness paper of Stanley and Koza;
the 2015 AI Safety Gridiron of Tecu and Hutter; Hutter's 2018 bottleneck
chapter; and Hutter's 2020 *Formalizing GPT-3*. Kleene's 1952 book, by
contrast, **is** verified, by two independent review records and by the
reference list of Moschovakis 2010. Where the book needs one of the eight
arguments, it is carried by a source that was verified — Moschovakis 2010,
Hofstadter 1979, Hutter 2005, Wolpert and Macready 1997, or the AGI Safety
Literature Review — and the ledger records which.

## DOI status at the time of this release

`10.5281/zenodo.25080747` is reserved and **not yet published**; it does not
resolve. Publishing it requires the Zenodo account that holds the
reservation. See `ZENODO_METADATA.md` for the two routes and what each one
implies for this repository.

## Citation

> Nelson Mc Kenzie, Gerald Enrique. *The Bounded Loop: Making Recursive
> Self-Improvement Safe in Open Models*. Tico Internet LLC, 2026 First
> Edition. DOI: 10.5281/zenodo.25080747.

## Licence

Apache License 2.0. See `LICENSE`.
