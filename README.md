# The Bounded Loop

**Making Recursive Self-Improvement Safe in Open Models**

Gerald Enrique Nelson Mc Kenzie · Tico Internet LLC · 2026 First Edition ·
Apache License 2.0 · DOI `10.5281/zenodo.25080747`

Recursive self-improvement is real, it is already happening in narrow forms,
and it has been sold as unsafe — often by people selling something else. This
book states what RSI is precisely enough that a reader can tell a loop from a
marketing word, reports what has actually worked and what has gone wrong with
every number traced to a paper, derives the safeguards from the failures, and
ships an end-to-end implementation in which every safeguard is enforced and
each one is shown failing when deliberately broken.

## What is in it

- **Part I — The phrase.** What self-improvement means and what "recursive"
  adds; the Victorian ancestry; the intelligence explosion and what is
  actually being sold; the taxonomy of what is *not* RSI; what can be
  verified at all; and the scope of the book.
- **Part II — The formalism.** Self-reference is not a contradiction; the
  Gödel machine; sequential self-improvement; intelligence as optimal
  search; the bottleneck; no free lunch and open-endedness.
- **Part III — The mechanisms.** The anatomy of an improvement step; self-play;
  self-generated data; self-rewarding models; self-modifying code and program
  search; test-time compute and self-distillation; open-ended evolution of
  self-improving agents.
- **Part IV — The record.** What improved and by how much; which of those
  systems were open; the economics of the loop; the negative results; and the
  claims a reader should refuse.
- **Part V — The failures.** Goodhart inside the loop; reward hacking as
  self-improvement; model collapse; recursive self-distillation; the agreeable
  model; and the failure taxonomy that the safeguards answer.
- **Part VI — The safeguards.** The verifier is outside the loop; the fixed
  anchor; capability separation; the invariant set; the bounded loop;
  reversibility and blast radius; drift monitoring and the audit trail; and
  what the safeguards do and do not buy.
- **Part VII — The implementation.** The whole thing end to end in one file:
  data, model, training, evaluation, the loop, the safeguards and the log —
  with the adversarial review that breaks each safeguard on purpose.

## The argument, in one paragraph

A self-improvement loop can be made **bounded, auditable and reversible**: a
fixed verifier the loop cannot write, a budget it cannot raise, an invariant
set that must hold across every accepted change, a checkpoint to return to,
and a log a third party can replay. What cannot be obtained is safety in the
strong sense, and the book says so where a reader would expect it to say
otherwise. The safeguards can only be checked by somebody outside the
organisation running the loop, which requires the model underneath it to be
inspectable — so the book is about **open models**, those whose training data,
training code and weights are published. For models that withhold those, no
claim about a self-improvement loop built on one is checkable by anyone
outside the provider. That is a statement about auditability, not about the
safety of any particular closed model, and the book does not blur the two.

## The reference implementation

`code/bounded_loop.py` is a single file with no third-party dependencies and
no installation step. It is end to end: its own deterministic data pipeline,
its own model written from the forward pass up, its own backpropagation and
optimisation, its own evaluation, the self-improvement loop, the safeguards
and the audit log. The loop improves the model's own hyperparameters and
training recipe.

```sh
cd code
python3 bounded_loop.py demo        # the tamper cases and the failure discipline
python3 bounded_loop.py selftest    # the checks, offline
python3 bounded_loop.py --help      # the subcommands
```

It is written for auditability, not for speed. It trains small models on
small data, and the book says plainly that it is a demonstration of the
pattern, not a training stack.

## Sources

The primary documents are in `research/sources/`, and the ledger is
`research/source_ledger.md`: the Model Openness Framework and its
specification; the position paper on benchmark construct validity; the papers
behind AlphaZero, FunSearch, AlphaEvolve, STaR, Self-Rewarding Language
Models, self-play fine-tuning, test-time compute scaling, and the recent work
on model collapse and on progressive misalignment; and the formal literature on
self-reference and on the limits of learning.

Every identifier was checked against a primary record, and the status of every
check is recorded in `research/source_ledger.md`: twenty-six verified rows, and
eight works whose identifiers could not be confirmed and are therefore not
printed in the book. The ledger also lists twenty-one identifiers that were
checked and found wrong, with what each one actually is, so that a book written
from memory does not get them right by accident.

## Building it

```sh
./build.sh                 # the book
sh build/make_covers.sh    # the covers
python3 build/make_ledger.py   # regenerate the consolidated source ledger
```

XeLaTeX is required. The build converges on the page count: the number in the
colophon is read, injected and re-read until it stops moving, and the build
fails loudly if it will not settle. `python3 build/verify.py` is the gate that
`build.sh` does not run; it applies the checklist to the finished PDF and
exits non-zero if any row fails.

## Licence

Apache License 2.0. See `LICENSE`.
