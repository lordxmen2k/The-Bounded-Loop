# Research log — Recursive Self-Improvement in AI Models

Chronological record of what was checked, what was decided, and why.

## 11 December 2026

### The decision to start

The author asked for an explanation of recursive self-improvement, and then
said it was for a new book. The explanation was therefore written to book
standards: every claim traced to a source, every identifier checked.

### The first error, caught before it cost anything

Three identifiers proposed from memory were checked against the arXiv
abstract pages in the first pass. One was right. Two were wrong: an
identifier for Hutter's *Formalizing GPT-3* resolved to a paper on the
cloudbow of planet Earth, and one for *Self-Rewarding Language Models*
resolved to a paper on fine-tuning GPT for astrophysical data. A third
candidate, for Stanley and Koza, turned out to be a paper on quasi-isometry
classes of groups.

The lesson is the house lesson and it is worth recording again: a plausible
identifier is not an identifier. Ten identifiers were checked and found wrong
in this pass. They are listed in `source_ledger.md` under "Identifiers
checked and found wrong", with what each one actually is, so that the next
pass does not rediscover them.

Four more were checked and found not to be registered at all: two books that
genuinely have no DOI (Bostrom's *Superintelligence*, Hutter's *Universal
Artificial Intelligence*), and two guessed DOIs for chapters that were never
registered. A book that prints a DOI for a work that has none is citing a
ghost.

### The shape of the book

The author's steer: the book is about RSI, and about how to implement it
safely. The first draft of the outline put attestation at the centre, on the
reasoning that the author's previous monograph was about attestation. That was
wrong: the attestation material is the *mechanism* that makes a self-modifying
system accountable, and it belongs in the safeguards part as one safeguard
among several, not as the thesis.

The outline was rewritten with the safeguards as Part VI and the implementation
as Part VII, and the failure taxonomy moved ahead of them so that every
safeguard has a failure to answer.

### The central figure

The failure-to-safeguard map: Goodhart, reward hacking, collapse, progressive
misalignment, sycophancy and runaway cost on one side; the fixed anchor,
capability separation, the invariant set, the bounded loop, reversibility and
the audit trail on the other; joined by lines. The book's argument is that
this map is not a list of good practices but a derivation, and that a loop
without the right-hand column is not a bounded loop.

### What is still unverified

Nine sources carry no confirmed identifier and are marked as such: Kleene
1952, Hofstadter and Anderson 1995, Omohundro 1988 twice, Stanley and Koza
2018, Tecu and Hutter 2015, Hutter 2018, Hutter 2020, and the AlphaTensor
Nature paper. None of these may be printed with an identifier until it is
checked against a primary record. The first three of them carry the formalism
of Part II, which means Part II cannot be drafted until they are resolved.

### The author's steer, and the second restructure

The author set four things: end-to-end Python for the implementation; a title
that stresses the secure and safe aspect, because RSI has been sold as
unsafe; PhD level, like the first monograph; and a scope limited to open
models rather than frontier models. A new DOI was supplied:
10.5281/zenodo.25080747.

The scope restriction is the one that changes the argument, and it was taken
as a demand that it be **verifiable rather than asserted**. The claim the book
now makes is not that frontier models are unsafe. It is that for a model whose
training data and training code are not published, no claim about a
self-improvement loop built on it is checkable by anyone outside the
provider, and a safety argument nobody outside can check is not a safety
argument. That distinction is stated in the outline, in the chapter that
defines the scope, and again in the safeguards part.

Four sources were checked to carry that argument, and all four are now in the
ledger with primary records: the Model Openness Framework (arXiv:2403.13784)
and its January 2025 specification, whose three classes were read directly
from the specification PDF; the position paper on benchmark construct validity
(arXiv:2111.15366); and
OLMo 2 (arXiv:2501.00656), whose own metadata block names the base data, the
training code and the checkpoints, and so gives a worked Class I example.

### The DOI

10.5281/zenodo.25080747 was checked at the time of writing and does not
resolve: doi.org returns 404 and the Zenodo records API returns "The
persistent identifier is not registered". As with the first monograph, this
is a reservation that only the owner's Zenodo account can activate. The
reserved-DOI route is the one to use, because it keeps the DOI the book
prints in seven places; the Zenodo GitHub integration mints a different one
and would require the book, both covers and the repository tag to be
rebuilt.

### The implementation, end to end

The author's instruction is end-to-end Python. The reference implementation
therefore carries its own data pipeline, its own model written from the
forward pass up, its own backpropagation and optimisation, its own
evaluation, the self-improvement loop, the safeguards and the audit log, in a
single file, standard library only, with nothing to install. The oracle is
then a separately maintained implementation of the same selection rule, as in
the first monograph.