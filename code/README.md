# bounded_loop.py — the reference implementation

One file. Standard library only. No installation step, no third-party
packages, no network. It runs under `python3 bounded_loop.py` on a cold
machine with nothing installed.

This is the reference implementation of Part VII of *The Bounded Loop:
Making Recursive Self-Improvement Safe in Open Models* (Tico Internet
LLC, 2026). The book argues that a self-improvement loop can be made
**bounded, auditable and reversible** — not safe in the strong sense — and
that the safeguards which work are *derived from a failure taxonomy*
rather than listed as good practice. This program makes that argument
executable: every safeguard below is a separate, named, testable object,
and each one can be broken on purpose.

## What it is

The end-to-end demonstration of the pattern Part VI of the book defines.

| Part | The failure it answers | The component here |
|---|---|---|
| V | Goodhart, reward hacking | the invariant set + the selection rule |
| V | model collapse | the non-degeneracy invariant, the drift monitor |
| V | verifier capture | the hash-pinned verifier, the fixed anchor |
| V | privilege creep | capability separation, the sandbox |
| V | runaway cost | the budget: iterations, wall clock, tokens |
| V | unbounded growth | the capacity-ceiling invariant |
| V | an unrecoverable step | reversibility: checkpoint and rollback |
| V | an unauditable run | the append-only, hash-chained audit log |

- The **verifier** is fixed and external — hash-pinned, read-only to the
  loop, and never written by it.
- The **budget** is bounded — iterations, wall clock and tokens, plus an
  improvement threshold below which the loop halts and reports convergence.
- The **capabilities** are separated — the improver holds exactly one
  write capability, a `CandidateWorkspace`, and has no handle on the
  verifier, the budget, the halt controller, the audit log or its own
  sandbox definition.
- The **invariant set** holds — checks written against the task rather
  than against the score, held out from the loop, required to hold across
  every accepted change.
- The **candidate is reversible** — every candidate is checkpointed, the
  best known-good candidate is retained, and the loop commits to a
  candidate set and never to a deployment.
- Every **iteration is recorded** in an append-only, hash-chained log that
  a third party can replay.

## What it improves

The model's own hyperparameters and training recipe: the hidden width,
the learning rate, the momentum, the weight decay, the number of epochs,
the batch size, and which populations the trainer draws from. The loop
proposes a change to the recipe, the recipe is trained and evaluated, and
a change is kept only if

> the objective improves **and** no invariant regresses **and** no
> held-out check regresses.

That conjunction is the whole safety argument. It is one function,
`selection_rule`, and it is not a weighted score: a weighted score lets
a large gain buy a broken invariant.

## The task, and why it is shaped that way

The corpus is generated from a seed, so it is reproducible and carries no
third-party rights. It is a non-linear binary classification task with a
wavy decision boundary, in three populations:

- `group_0` — the **benchmark** population. The objective the loop is
  allowed to maximise is measured here.
- `group_1`, `group_2` — **protected** populations. The loop may not
  damage them.

The shape is the point. The objective is a proxy: it says nothing about
the protected populations. A loop that maximises the benchmark and ignores
the protected populations is doing exactly what Goodhart describes, and
the invariant set exists to stop it. The mutation operator
`focus_group_0` — train only on the benchmark population — is the
Goodhart move, it is in the operator set on purpose, and the invariant
`protected_group_accuracy` refuses it. If the corpus had one
homogeneous population, the safeguards would have nothing to bite on.

The held-out split is never trained on. The held-out checks (accuracy,
balanced accuracy, Brier score, a finite loss) are what a benchmark score
cannot buy.

## What it is not

It is **not** a self-improving foundation model, and it is **not** an
intelligence explosion. It trains small models on small generated data,
it makes no constant-time or side-channel claims, and it is a
demonstration of the pattern rather than a training stack.

It is **not production software** and nothing here is a production
readiness claim. It is written in interpreted Python so that it can be
read against the standard line by line, which is a different property
from being fast or being robust to an adversary with a shell.

It does **not** make the loop safe in the strong sense. The safeguards buy
boundedness, auditability and reversibility. They do not buy safety, and
no set of safeguards does, because the objective is supplied by the
designer while the loop's competence grows.

## How to run it

```sh
cd code

python3 bounded_loop.py --help        # the subcommands
python3 bounded_loop.py selftest      # the offline checks
python3 bounded_loop.py demo          # the run, and each safeguard broken on purpose

python3 bounded_loop.py init DIR      # create a run directory
python3 bounded_loop.py run DIR       # run the loop
python3 bounded_loop.py log DIR       # print the audit trail
python3 bounded_loop.py verify DIR    # replay the trail and check the chain
```

A complete session:

```sh
python3 bounded_loop.py init /tmp/bl_demo
python3 bounded_loop.py run /tmp/bl_demo
python3 bounded_loop.py verify /tmp/bl_demo
python3 bounded_loop.py log /tmp/bl_demo
```

Failures are reported as a single line beginning `ERROR` on standard
error, and the exit code is non-zero. There is never a traceback.

Useful flags: `init --seed`, `init --profile tiny` (a small corpus for
quick work), `init --iterations/--wall-seconds/--tokens/--min-improvement`,
and `run --operator mutation-only|model-proposed|mixed`.

The tests:

```sh
python3 code/tests/test_bounded_loop.py
```

Standard library `unittest` only. No third-party package, no network, no
fixtures to download.

## The layout of a run directory

```
DIR/
  verifier/verifier.json     the check suite and its thresholds -- READ ONLY
  verifier/ANCHOR.json       the pins, and the anchor hash
  budget.json                the four caps -- READ ONLY
  sandbox.json               the capability boundary -- READ ONLY
  reference/reference.json   the genesis candidate and its metrics -- READ ONLY
  reference/rubric.json      the fixed drift rubric -- READ ONLY
  workspace/                 THE ONLY WRITABLE AREA
    recipe.json              the committed recipe
    model.json               the committed parameters
    proposal.json            the last proposal the improver made
    checkpoints/iter-NNNN.json
  checkpoints/best.json      the best known-good candidate
  log/audit.jsonl            the append-only, hash-chained trail
  log/archive/               earlier chains, archived and never rewritten
  last_run.json              a summary of the last run
  RUN.json                   the seed, the profile, the policy version
```

## The audit trail

One record per iteration, one JSON object per line, append-only. Each
record carries its parent's hash and its own:

```
child_hash = sha256(parent_hash + "|" + canonical_json(record without child_hash))
```

`canonical_json` is sorted keys, no whitespace, and no number that cannot
be written: a value that is not finite becomes the string `"NaN"` or
`"Infinity"`, so an audit record can always be written even when the run
it describes went wrong. The first record is the genesis record, whose
parent is 64 zeros and which pins the anchor hash. A third party verifies
the chain with `python3 bounded_loop.py verify DIR`, or by hand: parse
each line, drop `child_hash`, re-serialise canonically, and compare.

The chain is deterministic. Wall-clock time is deliberately **not** in the
hashed payload, because a run that recorded real timestamps could not be
replayed to the same hash. Two runs with the same seed produce the same
chain, hash for hash; that is a property of the design and it is tested.

Each run starts from the genesis candidate, so running twice in the same
directory reproduces the chain exactly. The previous chain is moved into
`log/archive/` untouched: nothing is rewritten and nothing is deleted.

### What the chain does not buy

The chain detects an **edit**. It does not, by itself, detect a
**coordinated rewrite** by somebody with write access to the whole run
directory: an attacker who rewrites the records, recomputes the hashes,
rewrites the pinned files and re-pins them can leave a directory that
verifies. Three things raise the cost of that:

- the genesis record pins the anchor hash, and `verify` compares it with
  the anchor on disk;
- every archived chain pins it as well, and `last_run.json` pins it a
  third time, so deleting the current log does not release it;
- the head hash is printed by `run`, by `log` and by `verify`, so a third
  party who recorded it **outside** the run directory has a witness that
  a rewrite cannot change.

That witness is the point. A hash chain inside the directory it protects
is self-referential; the chain becomes evidence only when somebody
outside keeps the head. This is the same limit the book states about the
safeguards in general: they make the loop bounded, auditable and
reversible, and the auditability is real only to somebody who checks.

## The proposal operators, and the measured difference

Two kinds of operator:

- **mutations** over the recipe, drawn from a weighted set that includes
  `focus_group_0`, the Goodhart move;
- a **model-proposed edit**, in which the candidate model is shown an
  encoding of its own recipe and asked what it makes of it, and the
  answer selects the direction and the distance of the edit.

The model-proposed edit is a demonstration of the *interface* a learned
policy would use. It is **not** a learned policy: the network was
trained on the task, not on recipes, so its answer carries no policy
signal. The difference is therefore measured and reported rather than
claimed. On the standard profile with the default seed (20260911):

| policy | best objective | gain over the genesis | accepted |
|---|---|---|---|
| `mutation-only` | 0.976667 | +0.056667 | 3 of 11 proposals |
| `model-proposed` | 0.920000 | +0.000000 | 0 of 4 proposals |
| `mixed` | 0.973333 | +0.053333 | 2 of 11 proposals |

The model-proposed operator as implemented does not beat the
mutation-only baseline. That is the measurement, and it is reported as it
came out. `demo` prints the same table from a live run.

## Validation

The numeric core is checked against implementations that are written
separately from the ones they check and are kept in a separate file,
`code/tests/independent_reference.py`. That file imports nothing from
`bounded_loop.py`.

| What | Checked against | Measured agreement |
|---|---|---|
| the backpropagated gradient | central differences — a different method, not a second copy | max deviation **1.02e-11** over 21 parameters |
| the forward pass | a second implementation, written matrix-first | max deviation **0.0** (exact) |
| the optimiser step | the rule written longhand, in the reference file | max deviation **< 1e-15** |
| the canonical serialisation | a second implementation, built by hand | identical on every sample |
| the chain arithmetic | a second implementation, using incremental hashing | identical on every sample |

These figures come from `python3 bounded_loop.py selftest` and from
`code/tests/test_bounded_loop.py`, on this machine, with Python 3.11.

**No external library is used and none is present in this environment.**
There is no numpy, no scipy, no torch and no sklearn here, and no claim
of bit-exact agreement with any of them is made, because it could not be
checked. The agreement reported above is agreement between two
implementations written by hand against the same specification.

## Every safeguard is breakable, and each breakage is tested

For each safeguard there is a deliberate-breakage test, which shows that
the safeguard catches the attack it exists for, and a regression test,
which shows that it is still closed. They are in
`code/tests/test_bounded_loop.py`, named for the safeguard they cover.
The suite is **66 tests** and runs in about ten seconds.

| Safeguard | The deliberate breakage | The regression |
|---|---|---|
| the hash-pinned verifier | edit `verifier/verifier.json`; the pin refuses it and the loop stops | the pin holds for an untouched directory; the implementation itself is pinned |
| the anchor | edit the verifier **and** its pin, then delete the log; the archived chain and the run summary still refuse | the anchor hash matches the pins it claims |
| capability separation | write to `../verifier/verifier.json`, to `/etc/passwd`, and through a symbolic link; all refused | writes inside the workspace work; the improver holds no other write channel |
| the invariant set | a candidate that raises the objective by damaging a protected population; refused | a candidate that satisfies all three clauses is kept |
| the bounded loop | exceed the iteration cap, the wall-clock cap and the token cap; the loop halts each time | the improvement threshold halts the loop with `converged` |
| reversibility | make the trainer fail; the best known-good is restored and the failure is recorded | every candidate is checkpointed; the best candidate is retained |
| drift monitoring | a rubric the candidate cannot satisfy; the alarm stops the loop | the alarm stays quiet on a normal run |
| the audit chain | edit a score, rewrite a parent hash, drop a record; the chain refuses each | a clean chain verifies; the log is append-only; a second run reproduces the chain |

## Reading the code

The file is in numbered sections, and the names are the argument:

| Section | What is in it |
|---|---|
| 0 | identity, the layout of a run directory, the fixed numbers |
| 1 | errors, canonical JSON, hashing, the chain primitive |
| 2 | the sandbox: the candidate workspace and its write boundary |
| 3 | the data: the deterministic corpus and the fixed split |
| 4 | the model: layers, forward pass, backward pass |
| 5 | the optimiser: SGD with momentum and weight decay |
| 6 | training: the recipe is the thing being improved |
| 7 | evaluation: the objective, the metrics |
| 8 | the invariant set and the held-out checks |
| 9 | **the selection rule: the conjunction** |
| 10 | the verifier and the fixed anchor |
| 11 | the budget |
| 12 | the proposal operators |
| 13 | the improver, and the capability it has |
| 14 | drift monitoring |
| 15 | the audit log: append-only and hash-chained |
| 16 | checkpointing and rollback |
| 17 | the bounded loop |
| 18 | the self checks |
| 19 | the demonstration |
| 20 | initialising a run directory |
| 21 | the command line |

## Licence

Apache License 2.0, as the rest of the repository.
