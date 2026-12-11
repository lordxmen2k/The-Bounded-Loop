# Zenodo deposit metadata — The Bounded Loop

## Title

The Bounded Loop: Making Recursive Self-Improvement Safe in Open Models

## Description

**Recursive self-improvement is real, it is already happening in narrow forms,
and it has been sold as unsafe — often by people selling something else.**

A self-improvement loop is a system that produces a better version of itself,
and a *recursive* one is a loop that improves the mechanism by which it
improves itself. This book states what that is precisely enough that a reader
can tell a loop from a marketing word; reports what has actually been done,
with every number traced to a paper and every identifier checked against a
primary record; and takes the failures seriously, because they are the
informative half.

From the failures it derives the safeguards: a fixed verifier that the loop
may read and may never write, a budget it cannot raise, an invariant set
written against the task rather than against the score and held out from the
loop, a checkpoint to roll back to, and an append-only hash-chained record of
every iteration that lets a third party replay the whole run. The central
claim is narrow and the book is careful about it: a self-improvement loop can
be made bounded, auditable and reversible. It cannot be made safe in the
strong sense, and the book says so where a reader would expect it to say
otherwise.

The safeguards can only be checked by somebody outside the organisation
running the loop, which requires the model underneath it to be inspectable. So
the book is about **open models** — those whose training data, training code
and weights are published, so that a third party can in principle re-derive
the training run and audit it. For models that withhold those, no claim about
a self-improvement loop built on one is checkable by anyone outside the
provider. That is a statement about auditability, not about the safety of any
particular closed model, and the book does not blur the two.

It then implements the thing end to end and in one file: its own data, its own
model written from the forward pass up, its own backpropagation and
optimisation, its own evaluation, the self-improvement loop, the safeguards and
the audit log. Every safeguard is then broken on purpose, and the finding that
results is closed by a correction and held closed by a regression test.

44 chapters in seven parts · Apache License 2.0.

## Creators

- **Name:** Nelson Mc Kenzie, Gerald Enrique
- **Affiliation:** Tico Internet LLC

## Fields

| Field | Value |
|---|---|
| Upload type | Publication → Book |
| Publication date | 2026-12-11 |
| Publisher | Tico Internet LLC |
| Language | English |
| Version | v1 |
| Rights | Open access |
| Licence | Apache License 2.0 |

## Keywords

### Ten generic search terms

1. artificial intelligence
2. machine learning
3. self-improvement
4. model evaluation
5. reproducibility
6. AI safety
7. model alignment
8. software supply chain
9. computer security
10. open science

### Ten specific to this book

1. recursive self-improvement
2. bounded improvement loop
3. capability separation
4. invariant set
5. audit trail
6. hash-chained log
7. Model Openness Framework
8. benchmark construct validity
9. model collapse
10. progressive misalignment

## Related identifiers

- `github.com/lordxmen2k/The-Bounded-Loop` — the sources of this book, the
  reference implementation it specifies, the build scripts, the research
  ledger and the scripts that compute every figure, as a related identifier of
  type Software with the GitHub scheme.
- The papers and specifications the book cites, as related identifiers of type
  Other with the DOI scheme: `10.1007/s11023-007-9079-x`,
  `10.1126/science.aar6404`, `10.1038/s41586-023-06924-6`,
  `10.1038/s41586-024-07566-y`, `10.1038/s41586-025-09761-x`.

## Files to upload

| File | What it is |
|---|---|
| `output/The-Bounded-Loop.pdf` | The book, covers included |
| `figures/cover_front.pdf` | The front cover, 6 × 9 in |
| `figures/cover_back.pdf` | The back cover, 6 × 9 in |

## Deposit

The DOI above, `10.5281/zenodo.25080747`, is the one reserved for this title
and the one printed in the book, on both covers and in the source files. At the
time of writing it is **reserved and not yet published**: a request to
`https://doi.org/10.5281/zenodo.25080747` returns 404, and the Zenodo
records API returns `"The persistent identifier is not registered"`.

Publishing it is the owner's action, because only the account that holds the
reservation can activate it. Two routes, and they are not equivalent.

### Route A — publish the reserved DOI (recommended)

1. Sign in to Zenodo and open the reserved record for
   `10.5281/zenodo.25080747`.
2. Upload the three files listed above.
3. Keep the title, description, creators, keywords and related identifiers
   exactly as they are written in this file.
4. Publish.

The DOI in the book then resolves to the deposit, and nothing in the book has
to change.

### Route B — the Zenodo GitHub integration

Enabling the GitHub integration in a Zenodo account creates a **new deposit
with a new DOI** for the repository; it does not attach the repository to the
reserved DOI. If that route is used, the minted DOI will not be the one
printed in the book, and the book must be rebuilt with the new value in
`source/identity.tex` (`\bookDOI`), then the covers rebuilt with
`sh build/make_covers.sh`, and the repository re-tagged.

Route A is the one that keeps the DOI the book already states in seven places.
