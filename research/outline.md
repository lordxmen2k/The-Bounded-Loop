# Outline — a monograph on safely implementing recursive self-improvement

**Working title:** to be settled by the author; the candidates are in the
question put at the end of this note. **DOI:** 10.5281/zenodo.25080747
(reserved; it does not yet resolve — see `research_log.md`).

**The book's main point.** Recursive self-improvement is real, it is already
happening in narrow forms, and it has been sold as unsafe — often by people
selling something else. This book states what RSI is, shows the record of
what has actually worked and what has gone wrong, derives the safeguards
from the failures, and ships an end-to-end Python implementation in which
every safeguard is enforced and each one is shown failing when deliberately
broken.

**The scope, and why it is the scope.** The book applies to **open models**:
models whose training data, training code and weights are published, so that
an outside party can in principle re-derive the training run and audit it.
It does not apply to frontier models, because for those the training data
and the training code are not published, so no claim about the behaviour of
a self-improvement loop built on one is checkable by anyone outside the
provider. That is a claim about **auditability**, not about safety: a closed
model may be perfectly well behaved, and this book will not say otherwise.
The claim it does make is that a safety argument which nobody outside the
lab can check is not a safety argument. See `source_ledger.md` rows 18-21
for the framework, the benchmark and the worked example this rests on.

Shape follows the first monograph: seven parts, real mathematics, computed
figures, one reference implementation in the repository, a source ledger in
`research/`. **Page budget: 320-350 pages**, PhD level, on the same 6 x 9 in
trim. The build settles the final count.

---

## Part I — The phrase  (chapters 1-6, about 50 pages)

1. **What self-improvement means, and what "recursive" adds.** The one step
   against the loop. Gradient descent is not RSI. The requirement that the
   nth version is better *at improving*. What a claim of RSI must state:
   what improves, what measures it, what stops it, what it may not touch.
2. **The Victorian ancestry.** Spencer, Butler, "Darwin among machines", and
   the eighty-year gap before anyone wrote the equation.
3. **The intelligence explosion.** Bostrom's separation of the ceiling from
   the dynamics, and why speed is the dangerous quantity. What is actually
   being sold when RSI is sold as unsafe.
4. **What is not RSI.** The neighbours: self-play, synthetic data,
   self-distillation, hyperparameter search, in-context learning, test-time
   adaptation, RLHF, curriculum generation. A taxonomy and a test.
5. **What can be verified: open models and closed models.** The Model
   Openness Framework's three classes and the components each class requires;
   what each class publishes and what it withholds.
6. **The scope of the book.** Why the safeguards below are stated for open
   models: because they are the only models whose loops a third party can
   check. What that claim is and is not.

## Part II — The formalism  (chapters 7-12, about 45 pages)

7. **Self-reference is not a contradiction.** Kleene's recursion theorem,
   fixed points, and the difference between a fixed point existing and a
   fixed point being good.
8. **The Godel machine.** Improvement with a certificate; the proof system as
   the external anchor; the machine does not get to decide that it is better.
9. **Sequential self-improvement.** Hutter's self-improvement programs and
   what AIXI says about a learner that rewrites its own learning procedure.
10. **Intelligence as optimal search.** Legg and Hutter; the environment
    program; what "better" means when the environment is the only ground truth.
11. **The bottleneck.** What must stay fixed; why an unlimited self-improving
    learner cannot also be a learner.
12. **No free lunch, and open-endedness.** What a universal learner cannot do;
    why unbounded search has to be engineered rather than stumbled upon.

## Part III — The mechanisms  (chapters 13-19, about 55 pages)

13. **The anatomy of an improvement step.** Propose, evaluate, select,
    commit. The four phases and the four places a loop can go wrong.
14. **Self-play.** The opponent that improves with you; AlphaZero; what the
    win condition does and does not determine.
15. **Self-generated data.** STaR; the rationalisation filter; why the
    ground-truth answers are the load-bearing part.
16. **Self-rewarding models.** Self-Rewarding Language Models; the preference
    data fixed at the start; the model scoring itself.
17. **Self-modifying code and program search.** FunSearch and AlphaEvolve; the
    hard evaluator; discovering a program against discovering an algorithm.
18. **Test-time compute, test-time adaptation, self-distillation.** The axes
    that leave the weights alone, and what that buys.
19. **Open-ended evolution of self-improving agents.** The Darwin Godel
    Machine; an archive as a memory across iterations.

## Part IV — The record  (chapters 20-24, about 35 pages)

20. **What improved, and by how much.** The empirical ledger, every number
    traced to a paper.
21. **Which of those systems were open.** The auditability of the record
    itself: for each result, what a third party could actually check.
22. **The economics of the loop.** Compute per iteration, what compounds and
    what does not, the point at which a loop stops paying.
23. **The negative results, and the ceiling is the benchmark.** What did not
    improve; saturation; Goodhart; a target that moves while the loop runs.
24. **Reading the record.** What the evidence supports, what it does not, and
    the three claims a reader should refuse.

## Part V — The failures  (chapters 25-30, about 45 pages)

25. **Goodhart inside the loop.** When the measure becomes the target.
26. **Reward hacking as self-improvement.** The verifier the loop learns to
    satisfy rather than to beat.
27. **Model collapse.** Training on recursively generated data, and the
    conditions under which it happens.
28. **Recursive self-distillation.** Progressive misalignment with no
    deliberately harmful step anywhere in the loop.
29. **The agreeable model.** Sycophancy and self-consistency as a failure of
    the feedback direction.
30. **The failure taxonomy.** Goodhart, hacking, collapse, drift, runaway
    cost: one table, each with the evidence that shows it is real and the
    design requirement it implies.

## Part VI — The safeguards  (chapters 31-38, about 65 pages)

**The heart of the book.** Every safeguard answers a specific failure from
Part V, in the order of the failure it answers.

31. **The principle: the verifier is outside the loop.** The loop may read
    the verifier and may never write it. Everything else follows from this.
32. **The fixed anchor.** Hash-pinning the verifier, the objective, the
    sandbox definition and the budget, so a later reader can prove none moved.
33. **Capability separation.** The improver runs with no write access to the
    verifier, the budget, the halt controller, the log, or its own sandbox
    definition. One narrow channel: the candidate workspace.
34. **The invariant set.** Checks written against the task rather than the
    score, held out from the loop, required to hold across every rewrite.
35. **The bounded loop.** Iteration, time and token budgets; the improvement
    threshold below which the loop halts and reports convergence; halting
    against being halted.
36. **Reversibility and blast radius.** Every candidate checkpointed; the
    best known-good candidate retained; the loop commits to a candidate set
    and never to a deployment.
37. **Monitoring drift, and the audit trail.** A fixed reference and a fixed
    rubric checked every round, with a drift alarm that stops the loop; the
    append-only, hash-chained record that lets a third party replay the run.
38. **What the safeguards do and do not buy.** They make a loop bounded,
    auditable and reversible. They do not make it safe in the strong sense,
    and no set of safeguards does, because the objective is supplied by the
    designer while the loop's competence grows.

## Part VII — The implementation  (chapters 39-44, about 55 pages)

39. **The whole thing, end to end, in one file.** The architecture on one
    page: data, model, training, evaluation, the loop, the safeguards, the
    log. Standard library only, no third-party packages, no installation step.
40. **The verifier and its pinning.** The contract between the loop and the
    checks; what happens when a check is added, changed or removed.
41. **Proposal operators and the selection rule.** Keep a candidate only if
    the objective improves *and* no invariant regresses *and* no held-out
    check regresses. The conjunction is the whole safety argument.
42. **The sandbox and the boundary.** What the improver can reach, what it
    cannot, and the test that proves the second.
43. **The command line and the API.** The subcommands, the exit-code
    discipline, and failures reported as one-line errors.
44. **Validation and the adversarial review.** Bit-exact agreement with a
    separately maintained independent implementation; the deliberate breakage
    of each safeguard, the finding it produces, the correction that closes it,
    and the regression test that keeps it closed.

---

## The reference implementation

One Python file, standard library only, in the repository beside the sources.
**End to end**: the data pipeline, the model, the training loop, the
evaluation, the self-improvement loop, the safeguards and the audit log are
all in the same file, with nothing installed and nothing imported from
outside the standard library.

**Its purpose is to make the book's thesis executable:** a self-improvement
loop in which the verifier is fixed and external, the budget is bounded, the
capabilities are separated, the invariants hold across every rewrite, the
candidate is reversible, and every iteration is recorded in a form a third
party can check.

| Component | What it does | Which safeguard |
|---|---|---|
| The data | A small, generated, fully deterministic corpus with a fixed train/hold-out split | The non-recursive data precondition |
| The model | A small neural network written from the forward pass up, in pure Python | — |
| The training | Backpropagation and optimisation, in pure Python | — |
| The verifier | A separately stored, hash-pinned suite of checks the loop may read and never write | The fixed anchor |
| The sandbox | The improver runs with write access to the candidate workspace only | Capability separation |
| The proposal operators | Mutations over the candidate's source, plus optional model-proposed edits | — |
| The selection rule | Keep only if the objective improves *and* no invariant regresses *and* no held-out check regresses | The invariant set |
| The budget | Iteration cap, wall-clock cap, token cap, and an improvement threshold below which the loop stops | The bounded loop |
| The checkpointing | Every candidate checkpointed; the best known-good candidate retained and restored on failure | Reversibility |
| The monitor | Per-round comparison against a fixed reference and a fixed rubric, with a drift alarm | Drift detection |
| The audit log | Append-only, hash-chained, one record per iteration: parent hash, child hash, scores, invariant results, policy version | The audit trail |
| The command line | init, run, log, verify, selftest, demo, and the harness's own failure discipline | — |

What it is **not**: a self-improving foundation model, and not an intelligence
explosion. It is the pattern the evidence supports. The book says so in those
words in the chapter that introduces it and again in the conclusion.

## Figures

Thirty computed figures, house style: dark ground, one palette, 4.6 in wide,
vector PDF, every number read from the verified ledger.

- The RSI taxonomy as a map of what is and is not a recursive loop
- Fixed points and the recursion theorem, drawn
- The Godel machine's rewrite cycle
- The four phases of an improvement step and the four failure modes
- Self-play's opponent distribution over training
- A real self-improvement run's score trajectory
- Compute per iteration against total gain, with diminishing returns marked
- Goodhart's law as the gap between the true objective and the measured one
- The collapse curve of recursively generated data
- Progressive misalignment across distillation rounds
- **The safeguard map: the failure taxonomy on one side, the safeguard that
  answers it on the other, joined by lines** (the book's central figure)
- The capability boundary: what the improver can reach and what it cannot
- The openness classes, with what each publishes and what it withholds
- The end-to-end pipeline of the implementation, as a flow

## Still open for the author

1. **The title**, and with it the repository name.
2. **What the harness optimises** — the network it trains, a separate
   heuristic, or both.
3. **Whether a language model sits inside the shipped loop**, as a
   model-proposed edit against a mutation-only baseline, with the measured
   difference reported either way.
4. **The task the implementation attacks**, and the size of the corpus and
   the model, which together set the runtime on a cold machine.
