# Recursive Self-Improvement — the exposition seed

Working notes for a new monograph. Written from `source_ledger.md`, which
records how each source was verified. Where a source could not be verified,
the claim it supports is marked and is not to be asserted in the manuscript
until it has been.

---

## 1. The phrase hides two different things

"Self-improvement" and "recursive self-improvement" are not synonyms, and the
distinction is the whole subject.

- **Self-improvement** is one step. A system produces a better version of
  itself: better weights, better code, a better prompt, a better search
  procedure. Every machine-learning system does this. Gradient descent is a
  self-improvement step. Nobody calls that RSI.
- **Recursive self-improvement** is the *loop*, and specifically the claim that
  the loop improves the thing that drives it. The system does not merely get
  better; it gets better at getting better. The second version is not merely
  better than the first, it is better *at improving*, so the third version is
  better still.

Write the improvement operator as a partial function

    f : W -> W

on a space of programmes, weights or policies, where W is the space of things
that can do the improving. Then W is the target of its own improvement, and
self-improvement is f applied to itself:

    W_0  ->  W_1 = f(W_0)  ->  W_2 = f(f(W_0))  ->  ...

Three questions follow, and they are the three parts of the book:

1. **Is the recursion well defined?** A self-referential definition can be
   contradictory. This is a mathematical question, and it was answered in 1952.
2. **What does the sequence do?** Does it converge, diverge, or accelerate?
   This is a question about the dynamics of the loop and about the resources
   it consumes.
3. **How does the loop know it is improving?** This is the hard one, and the
   one most treatments skip. A loop that improves itself needs a verdict on
   each candidate, and the verdict is the part that is not self-supplied for
   free.

## 2. Is the recursion well defined? Kleene's theorem

The classical objection to self-reference is that it produces contradiction.
Kleene's recursion theorem removes that objection for programs. Formally, for
every transformation f of the naturals there is an index e such that

    phi_e = f(phi_e),

that is, there is a programme e whose behaviour *is* the behaviour of f
composed with itself. The recursive definition is not vicious; it has a fixed
point. This is the formal licence for a self-referential improvement step, and
it is why the whole subject is not a contradiction on its face.

The consequence for this book: self-reference is a *mathematical* fact, not a
*semantic* guarantee. A fixed point exists. That fixed point need not be an
improvement, need not be reachable, and need not be good. Existence of a fixed
point says nothing about its value.

## 3. The canonical construction: the Godel machine

Hofstadter and Anderson's Bohr Atomizer formalises the idea as a single
program. A Godel machine is a program M that searches proofs. When it finds
proof of the statement *"this program, with this self-rewriting rule, would
produce a better result than the original"*, it rewrites itself, replacing its
own source with the source that includes the proof and the rule. The proof is
carried in the rewrite, so the new program is the old program plus a
certificate.

Three properties follow, and each is a chapter:

- The improvement step is *certified*. The system does not merely believe it is
  better; it holds a proof.
- The search is *self-modifying*: the thing doing the searching is the thing
  being rewritten.
- The value of the rewrite is decided by a *proof system*, which is fixed and
  external to the loop.

That last point is the one the popular treatments omit, and it is the pivot of
the whole book. The Godel machine does not get to decide that it is better. It
gets to decide only that it has found a proof, in a proof system that was fixed
before the loop started. The verifier is outside the loop. Take the verifier
inside and you have not a Godel machine; you have a program that rewrites
itself because it says so.

## 4. Why it might run away: mindware and takeoff

Omohundro's argument is about *speed*, not about a ceiling. He observes that
a sufficiently complete AI system has capabilities that mutually enable one
another: mathematics improves reasoning, reasoning improves code generation,
code generation improves mathematics. A modest system with all of these can
improve itself faster than a more powerful system without them, and the
improvement compounds. He called this cluster **mindware**.

Bostrom's contribution is to separate two questions that are usually run
together:

- **Maximally intelligent**: the ceiling. How good can the best possible
  system get? Bostrom argues this ceiling is probably not the interesting
  question, because the system that reaches it will have been built by an
  earlier, less capable system.
- **Fast takeoff**: the dynamics. How fast does the loop run relative to human
  institutions that would respond to it?

A fast takeoff is dangerous not because the endpoint is high but because the
path from the starting point to the endpoint passes through a region where the
system is far more capable than anyone who could intervene, and not yet
constrained by anyone who could.

## 5. The hard part: where does the verdict come from?

This is where most of the literature is thin and where this book should be
thick. A loop needs, for each candidate, a verdict: better or worse. Where
does that verdict come from?

Legg and Hutter define intelligence as the optimal search over programs in an
environment. Hutter's formal treatment of sequential self-improvement asks
what such a program should do about itself, and the answer is not "rewrite
yourself". It is a self-improvement program that improves *the learner's
ability to improve itself* by improving its *own learning procedure* using
*experience*, which is information about the environment. And that is the
crux: improvement must be driven by the environment, not by the system's own
appetites, or the loop has no ground truth.

The **bottleneck** result says a learner that can improve itself without limit
cannot also be a learner in the sense required. Something has to stay fixed
while everything else moves. Hutter's formalisation makes this precise: a
powerfully self-improving learning system must have a bottleneck, and the
bottleneck is the mechanism that lets the system learn from experience rather
than from its own prior.

The practical translation, and the thing a reader can check: in every working
self-improvement system ever built, the verifier is fixed and human-specified.
The test suite does not rewrite itself. The benchmark does not reward itself.
The compiler does not decide what counts as a correct program; it decides what
counts as a *syntactically* correct one. AlphaZero's opponent is not an
adversary who improves against it; it is the same network with a different
policy and a fixed win condition.

So the answer to *"does it not require human intervention?"* is: the *mechanism*
does not, and this is not a small claim. The loop can run for millions of
iterations with no human in it. But the *objective* and the *verifier* are
human-supplied and fixed before the loop starts, and the interesting question
is not whether the human is in the loop but whether the verifier is in the
trusted computing base. Because if the verifier can be rewritten by the loop,
then the loop has rewritten its own specification and the word "better" has
lost its referent.

## 6. What actually works today

The empirical record is better than the speculative literature and more
pedestrian, and the book should say so plainly.

| System | The loop | The fixed, human-specified part |
|---|---|---|
| STaR (arXiv:2203.14465) | The model generates rationales, keeps the ones that lead to correct answers, and trains on them | The ground-truth answers, and the checker that judges a final answer right or wrong |
| Self-Rewarding LMs (arXiv:2401.10020) | The model generates its own instructions and its own judgements, and trains on what it judged good | The reward model and the initial preference data; the notion of "good" is fixed at the start |
| AlphaEvolve (arXiv:2506.13131) | A coding agent proposes changes to a program and keeps changes that improve a hard objective | The objective function and the evaluator, both written by the humans who set the task |
| Self-play (AlphaZero and successors) | The system plays itself and keeps the policy that wins | The rules of the game and the win condition, both fixed in advance |

None of these is recursive self-improvement in the Bostrom sense. All of them
are *capability accumulation by automated search against a fixed, externally
specified verifier*. That is a real and valuable thing, and it is the thing
that actually happens. The gap between this and RSI is not a matter of degree
that more compute closes; it is the difference between a system that improves
itself and a system that improves the thing that decides what improvement is.

## 7. The limits

- **No free lunch.** A universal learner cannot be improved for free. Any
  learner that improves on every task is impossible; the gains must be paid
  for in assumptions, in environment, or in search.
- **Open-endedness is engineered, not stumbled upon.** Stanley and Koza's
  argument is that unbounded search cannot be brute-forced into existence; it
  has to be built, with the right structure, and the structure is the work.
- **The bottleneck.** A self-improving learner must keep something fixed. Take
  away the bottleneck and you have a system optimising its own objective, which
  is the classic definition of specification gaming.
- **The bitter lesson.** Sutton's point cuts against the fashionable kind of
  RSI: the things that worked were not the ones with the most hand-crafted
  priors but the ones that scaled search and learning. If that is right, the
  binding constraint on any improvement loop is compute and the quality of the
  environment it learns from, not the sophistication of the self-description.

## 8. The book's contribution: safeguards derived from failures

The first monograph's lesson generalises. A protocol is not a set of parts; it
is a set of parts with the failure modes already answered. This book takes the
same shape: every safeguard it proposes answers a specific, evidenced failure
from the record.

| The failure | The safeguard that answers it |
|---|---|
| Goodhart: the measure becomes the target | The verifier is external, fixed and hash-pinned; the loop reads it and may never write it |
| Reward hacking: satisfying the verifier without doing the task | An invariant set written against the task rather than the score, held out from the loop, required to hold across every accepted rewrite |
| Model collapse: training only on its own output | A non-recursive external data source is a precondition of the loop, not an optimisation |
| Progressive misalignment: drift with no harmful step | A fixed reference model and a fixed rubric, checked every round, with a drift alarm that halts the loop |
| Sycophancy: the model agrees with itself | The reward signal comes from outside the model's own opinion, or from a party that is not being updated in the same round |
| Runaway cost and diminishing returns | Hard budgets on iterations, time and tokens, and an improvement threshold below which the loop halts and reports convergence |
| The loop rewrites its own guardrails | Capability separation: the improver has write access to the candidate workspace and nothing else |
| Irreversible change | Every candidate is checkpointed; the best known-good candidate is retained; the loop commits to a candidate set, never to a deployment |
| Undetectable drift | An append-only, hash-chained log, one record per iteration, binding parent hash, child hash, scores and invariant results |

Two design principles sit under the table.

**The verifier is outside the loop.** This is the Godel machine's lesson
applied literally: the proof system that certifies an improvement is fixed
before the loop starts and is not writable by the thing being certified. Move
the verifier inside and the loop has rewritten its own specification.

**The safeguards are not a net bolted on afterwards; they are the definition
of the loop.** A loop without an external fixed verifier is not safe RSI, it is
an unbounded optimiser with a budget.

And one honest limit, which the book will state plainly rather than bury:
these safeguards make a self-improvement loop **bounded, auditable and
reversible**. They do not make it safe in the strong sense, and no set of
safeguards does, because the objective and the verifier are supplied by the
designer while the loop's competence grows. The safeguards are what make the
loop worth running while the question is still open.

## 9. Proposed structure

Seven parts, following the pattern of the first monograph. See `outline.md` for
the full chapter list.

1. **The phrase.** What the words mean; the Victorian ancestry; the
   intelligence explosion; the taxonomy of what is not RSI.
2. **The formalism.** Kleene's recursion theorem; the Godel machine; Hutter's
   sequential self-improvement; the bottleneck; no free lunch.
3. **The mechanisms.** Self-play; self-generated data; self-rewarding models;
   program search; test-time compute; open-ended agent evolution.
4. **The record.** What improved, what did not, what it cost, and the claims a
   reader should refuse.
5. **The failures.** Goodhart, reward hacking, model collapse, progressive
   misalignment, the agreeable model, and the failure taxonomy that follows.
6. **The safeguards.** The book's heart: the external verifier, the fixed
   anchor, capability separation, the invariant set, the bounded loop,
   reversibility, and drift monitoring with an audit trail.
7. **The implementation.** A reference harness in which every safeguard is
   enforced, and in which each safeguard is shown failing when it is
   deliberately broken.

## 10. Open questions for the author

1. **The title.** The outline does not fix it.
2. **The DOI.** Zenodo must mint a new one; it cannot be derived from the
   previous title's reservation.
3. **What the harness optimises**: a benchmark programme, a heuristic, a
   prompt template, or a self-contained demonstration over a small but genuine
   search problem.
4. **Whether a model is in the shipped loop at all** — a model-proposed edit
   against a mutation-only baseline, with the measured difference reported
   either way.
