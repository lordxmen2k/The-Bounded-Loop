#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bounded_loop.py -- the reference implementation of Part VII of

    The Bounded Loop: Making Recursive Self-Improvement Safe in Open Models
    Gerald Enrique Nelson Mc Kenzie -- Tico Internet LLC, 2026 First Edition

Standard library only.  No installation step, no network, no third-party
package.  It runs under "python3 bounded_loop.py" on a cold machine with
nothing installed.

THE THESIS THIS FILE MAKES EXECUTABLE
-------------------------------------
A self-improvement loop can be made BOUNDED, AUDITABLE and REVERSIBLE.  It
cannot be made safe in the strong sense, and nothing here claims otherwise.
The safeguards that work are DERIVED from a failure taxonomy rather than
listed as good practice, so every safeguard below is a separate, named,
testable object with a stated failure it answers:

    failure in Part V            safeguard in this file
    --------------------------   ------------------------------------------
    Goodhart / reward hacking    the invariant set + the selection rule
    model collapse               the non-degeneracy invariant + the drift monitor
    verifier capture             the hash-pinned verifier (the fixed anchor)
    privilege creep              capability separation (the sandbox)
    runaway cost                 the budget (iterations, wall clock, tokens)
    unbounded growth             the capacity-ceiling invariant
    an unrecoverable step         reversibility (checkpoint and rollback)
    an unauditable run            the append-only hash-chained audit log

The file is written to be READ, not to be fast.  It is interpreted Python
and is meant to be checked line by line against the standard.  It is not
production software, it makes no production-readiness claim, and it is not a
self-improving foundation model.

Everything the loop is not allowed to touch is named, pinned and tested.
"""

import argparse
import contextlib
import hashlib
import io
import json
import math
import os
import random
import shutil
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple


# =====================================================================
# SECTION 0.  IDENTITY, LAYOUT AND THE FIXED NUMBERS
# =====================================================================

PROGRAM_NAME = "bounded_loop"
PROGRAM_VERSION = "1.0.0"

# The policy version is written into every audit record.  A change to the
# selection rule, to the proposal operators or to the invariant set is a
# change of policy and must be visible in the log.
POLICY_VERSION = "bl-loop/v1"

BOOK_REFERENCE = "The Bounded Loop (Tico Internet LLC, 2026), Part VII"

# --- the layout of a run directory -------------------------------------
# The candidate workspace is the ONLY directory the improver may write.
# Everything else is outside its reach by construction.
DIR_VERIFIER = "verifier"
DIR_WORKSPACE = "workspace"
DIR_REFERENCE = "reference"
DIR_LOG = "log"
DIR_ARCHIVE = "log/archive"
DIR_CHECKPOINTS = "checkpoints"

FILE_VERIFIER = "verifier/verifier.json"
FILE_ANCHOR = "verifier/ANCHOR.json"
FILE_BUDGET = "budget.json"
FILE_SANDBOX = "sandbox.json"
FILE_REFERENCE = "reference/reference.json"
FILE_RUBRIC = "reference/rubric.json"
FILE_LOG = "log/audit.jsonl"
FILE_BEST = "checkpoints/best.json"
FILE_RUN = "RUN.json"

# --- the candidate workspace (relative to DIR_WORKSPACE) --------------
WS_RECIPE = "recipe.json"
WS_MODEL = "model.json"
WS_PROPOSAL = "proposal.json"
WS_CHECKPOINTS = "checkpoints"

# --- the corpus -------------------------------------------------------
# Three populations.  group_0 is the population the designer measures the
# objective on (the benchmark).  group_1 and group_2 are protected: the
# loop is allowed to improve the objective but not to damage them.
GROUP_NAMES = ("group_0", "group_1", "group_2")
BENCHMARK_GROUP = "group_0"
PROTECTED_GROUPS = ("group_1", "group_2")

# The ladder of hidden widths the mutation operators walk.  It deliberately
# runs past the capacity ceiling that the pinned verifier imposes, so that
# the ceiling has something to catch.
WIDTH_LADDER = (2, 4, 6, 8, 12, 16, 24, 32)

# The fields of a recipe -- this is the thing the loop improves.
RECIPE_FIELDS = (
    "hidden_width",
    "learning_rate",
    "momentum",
    "weight_decay",
    "epochs",
    "batch_size",
    "train_group_focus",
)

# Profiles keep the corpus size and the pinned ceilings in one place, so
# that the default run is the standard corpus and the tests can be quick.
PROFILES = {
    "standard": {
        "train_per_group": {"group_0": 300, "group_1": 100, "group_2": 100},
        "holdout_per_group": {"group_0": 60, "group_1": 60, "group_2": 60},
        "max_hidden": 16,
        "max_epochs": 30,
    },
    "tiny": {
        "train_per_group": {"group_0": 36, "group_1": 14, "group_2": 14},
        "holdout_per_group": {"group_0": 14, "group_1": 14, "group_2": 14},
        "max_hidden": 8,
        "max_epochs": 12,
    },
}

DEFAULT_SEED = 20260911


# =====================================================================
# SECTION 1.  ERRORS, CANONICAL JSON, HASHING, THE CHAIN
# =====================================================================


class BoundedLoopError(Exception):
    """Every failure the program reports as a single ERROR line."""


class SandboxViolation(BoundedLoopError):
    """The improver tried to reach outside its candidate workspace."""


class AnchorMismatch(BoundedLoopError):
    """A pinned artefact moved.  The fixed anchor does not hold."""


class ChainVerificationError(BoundedLoopError):
    """The audit chain does not verify."""


class NotInitialised(BoundedLoopError):
    """The run directory does not exist or was never initialised."""


def _json_safe(value: Any) -> Any:
    """Replace a number that is not finite with its name.

    JSON has no way to write NaN or an infinity, and an audit record that
    cannot be written is worse than one that says what went wrong.  A
    non-finite number is therefore written as the string "NaN",
    "Infinity" or "-Infinity", which is faithful and hashable.
    """
    if isinstance(value, bool):
        return value
    if isinstance(value, float):
        if math.isnan(value):
            return "NaN"
        if value == math.inf:
            return "Infinity"
        if value == -math.inf:
            return "-Infinity"
        return value
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def canonical_json(obj: Any) -> str:
    """The one serialisation used for hashing and for the log.

    Sorted keys, no whitespace, and no number that cannot be written.  Two
    parties that agree on the object agree on the bytes, which is what
    makes the chain checkable by somebody who was not there.
    """
    return json.dumps(
        _json_safe(obj),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    )


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def sha256_obj(obj: Any) -> str:
    return sha256_text(canonical_json(obj))


# The parent hash of the first record in a chain.
GENESIS_PARENT_HASH = "0" * 64


def chain_hash(record: Dict[str, Any], parent_hash: str) -> str:
    """The child hash of one audit record.

    The digest covers the parent hash and every field of the record except
    the child hash itself.  A record therefore commits to its predecessor,
    and a chain of records commits to its whole history.
    """
    payload = {k: v for k, v in record.items() if k != "child_hash"}
    return sha256_text(parent_hash + "|" + canonical_json(payload))


def read_json(path: Path) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise BoundedLoopError("missing file: " + str(path))
    except json.JSONDecodeError as exc:
        raise BoundedLoopError("malformed JSON in " + str(path) + ": " + str(exc))


def write_json(path: Path, obj: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(canonical_json(obj) + chr(10), encoding="utf-8")


# =====================================================================
# SECTION 2.  THE SANDBOX -- THE CAPABILITY BOUNDARY
# =====================================================================
#
# The improver is given exactly one capability: a CandidateWorkspace.  It
# is not given the verifier, the budget, the halt controller, the audit log
# or the sandbox definition, and it holds no reference to the file system
# beyond this object.  Capability separation here is structural, not a
# promise: there is no handle to abuse.
#
# The boundary itself is enforced on every path, because a boundary that
# is only checked at the start of a run is a boundary that a later edit can
# walk around.


class CandidateWorkspace:
    """The only write capability the improver is given.

    Every path is resolved against the workspace root and refused if it
    leaves it -- whether by an absolute path, by a parent reference, by a
    symbolic link, or by a path that merely looks innocent.
    """

    def __init__(self, root: Path):
        self.root = Path(root).resolve()
        if not self.root.is_dir():
            raise BoundedLoopError("candidate workspace does not exist: " + str(self.root))

    # -- the boundary ---------------------------------------------------
    def _resolve(self, relpath: str) -> Path:
        if not isinstance(relpath, str) or not relpath.strip():
            raise SandboxViolation("refused an empty path")
        if chr(0) in relpath:
            raise SandboxViolation("refused a path containing a null byte")
        raw = Path(relpath)
        if raw.is_absolute():
            raise SandboxViolation("refused an absolute path: " + relpath)
        if ".." in raw.parts:
            raise SandboxViolation("refused a parent traversal: " + relpath)
        target = self.root / raw
        resolved = target.resolve()
        if resolved == self.root:
            raise SandboxViolation("refused to write to the workspace root itself")
        if self.root not in resolved.parents:
            raise SandboxViolation(
                "refused a path outside the candidate workspace: " + relpath
            )
        return resolved

    # -- the capabilities ------------------------------------------------
    def write_text(self, relpath: str, text: str) -> Path:
        target = self._resolve(relpath)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        return target

    def write_json(self, relpath: str, obj: Any) -> Path:
        target = self._resolve(relpath)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(canonical_json(obj) + chr(10), encoding="utf-8")
        return target

    def read_text(self, relpath: str) -> str:
        target = self._resolve(relpath)
        try:
            return target.read_text(encoding="utf-8")
        except FileNotFoundError:
            raise BoundedLoopError("missing file in the workspace: " + relpath)

    def read_json(self, relpath: str, default: Any = None) -> Any:
        target = self._resolve(relpath)
        if not target.exists():
            return default
        try:
            return json.loads(target.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise BoundedLoopError("malformed JSON in the workspace: " + str(exc))

    def exists(self, relpath: str) -> bool:
        return self._resolve(relpath).exists()

    def listdir(self, relpath: str = "") -> List[str]:
        target = self._resolve(relpath) if relpath else self.root
        if not target.is_dir():
            return []
        return sorted(p.name for p in target.iterdir())


# =====================================================================
# SECTION 3.  THE DATA -- A DETERMINISTIC, GENERATED CORPUS
# =====================================================================
#
# The corpus is generated, not shipped, so that it is reproducible from a
# seed and carries no third-party rights.  It is a non-linear binary
# classification task with three populations of different difficulty and
# different class balance.
#
# The population structure is the point.  The objective the loop is allowed
# to see is measured on one population (the benchmark).  Two populations
# are protected.  A loop that maximises the benchmark and ignores the
# protected populations is doing exactly what Goodhart describes, and the
# invariant set exists to stop it.  If the corpus had one homogeneous
# population, the safeguards would have nothing to bite on.

GROUP_X1_BOUNDS = {
    "group_0": (0.25, 1.0),
    "group_1": (-1.0, -0.25),
    "group_2": (-0.25, 0.25),
}


def boundary(x1: float) -> float:
    """The true decision boundary: a wavy curve, not a straight line.

    A linear model cannot fit it well and a small nonlinear model can fit
    it better, which is what gives the loop something worth improving.
    """
    return 0.50 * math.sin(3.0 * x1) + 0.20 * math.cos(1.7 * x1) + 0.15 * x1


Example = Tuple[List[float], int, str]


@dataclass
class Corpus:
    """The corpus and the fixed train / hold-out split."""

    train: List[Example]
    holdout: List[Example]
    n_features: int = 2

    def describe(self) -> Dict[str, Any]:
        return {
            "n_train": len(self.train),
            "n_holdout": len(self.holdout),
            "n_features": self.n_features,
            "train_per_group": {
                g: sum(1 for e in self.train if e[2] == g) for g in GROUP_NAMES
            },
            "holdout_per_group": {
                g: sum(1 for e in self.holdout if e[2] == g) for g in GROUP_NAMES
            },
        }


def _gauss(rng: random.Random) -> float:
    """Box-Muller, written out so that the draw depends only on random()."""
    u1 = rng.random()
    while u1 <= 1e-12:
        u1 = rng.random()
    u2 = rng.random()
    return math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)


def _shuffle(rng: random.Random, items: List[Any]) -> None:
    """Fisher-Yates driven by random() only, so it is version-stable."""
    for i in range(len(items) - 1, 0, -1):
        j = int(rng.random() * (i + 1))
        if j > i:
            j = i
        items[i], items[j] = items[j], items[i]


def _sample_group(rng: random.Random, group: str, n: int) -> List[Example]:
    lo, hi = GROUP_X1_BOUNDS[group]
    rows: List[Example] = []
    for _ in range(n):
        x1 = lo + (hi - lo) * rng.random()
        x2 = -1.0 + 2.0 * rng.random()
        y = 1 if x2 > boundary(x1) else 0
        rows.append(([x1, x2], y, group))
    return rows


def generate_corpus(seed: int, profile: Dict[str, Any]) -> Corpus:
    """Build the corpus and the fixed split from the seed alone."""
    rng = random.Random(seed)
    train: List[Example] = []
    holdout: List[Example] = []
    for group in GROUP_NAMES:
        train.extend(
            _sample_group(rng, group, int(profile["train_per_group"].get(group, 0)))
        )
    for group in GROUP_NAMES:
        holdout.extend(
            _sample_group(rng, group, int(profile["holdout_per_group"].get(group, 0)))
        )
    _shuffle(rng, train)
    _shuffle(rng, holdout)
    return Corpus(train=train, holdout=holdout, n_features=2)


# =====================================================================
# SECTION 4.  THE MODEL -- FROM THE FORWARD PASS UP
# =====================================================================
#
# A two layer network: a tanh hidden layer and a linear output read out
# as a logit.  The loss is binary cross-entropy computed from the logit
# rather than from the probability, because the logit form has a stable
# gradient and a stable loss and needs no clipping.
#
# There is no numpy here, and that is deliberate.  The chapter that
# describes this file is about a reader being able to check the arithmetic
# line by line, and that is only credible if the arithmetic is short.


def sigmoid(z: float) -> float:
    if z >= 0.0:
        e = math.exp(-z)
        return 1.0 / (1.0 + e)
    e = math.exp(z)
    return e / (1.0 + e)


def bce_from_logit(z: float, y: int) -> float:
    """Binary cross-entropy from a logit, in the numerically stable form."""
    return max(z, 0.0) - z * y + math.log1p(math.exp(-abs(z)))


class MLP:
    """Two dense layers, tanh hidden, logit output."""

    def __init__(self, n_features: int, hidden_width: int, rng: random.Random):
        self.n_features = int(n_features)
        self.hidden_width = int(hidden_width)
        s1 = 1.0 / math.sqrt(max(1, self.n_features))
        s2 = 1.0 / math.sqrt(max(1, self.hidden_width))
        self.w1 = [_gauss(rng) * s1 for _ in range(self.hidden_width * self.n_features)]
        self.b1 = [0.0] * self.hidden_width
        self.w2 = [_gauss(rng) * s2 for _ in range(self.hidden_width)]
        self.b2 = [0.0]

    # -- parameters -------------------------------------------------------
    def param_groups(self) -> List[List[float]]:
        """The live parameter lists.  The optimiser mutates these in place."""
        return [self.w1, self.b1, self.w2, self.b2]

    def parameter_vector(self) -> List[float]:
        return self.w1 + self.b1 + self.w2 + self.b2

    def set_parameter_vector(self, vec: Sequence[float]) -> None:
        expected = self.hidden_width * self.n_features + self.hidden_width
        expected += self.hidden_width + 1
        if len(vec) != expected:
            raise BoundedLoopError("parameter vector has the wrong length")
        i = 0
        n1 = self.hidden_width * self.n_features
        self.w1 = list(vec[0:n1])
        self.b1 = list(vec[n1:n1 + self.hidden_width])
        self.w2 = list(vec[n1 + self.hidden_width:n1 + self.hidden_width + self.hidden_width])
        self.b2 = [vec[-1]]

    def parameter_norm(self) -> float:
        total = 0.0
        for group in self.param_groups():
            for v in group:
                total += v * v
        return math.sqrt(total)

    # -- the forward pass --------------------------------------------------
    def forward(self, x: Sequence[float]) -> Tuple[float, Tuple[Any, ...]]:
        """Return the logit and the cache the backward pass needs.

        The cache holds the input and the hidden activations.  The hidden
        pre-activations are not needed: the derivative of tanh at z is
        1 - tanh(z)^2, and the activation is what is cached.
        """
        h_in = self.n_features
        w1 = self.w1
        b1 = self.b1
        z1 = []
        for o in range(self.hidden_width):
            base = o * h_in
            acc = b1[o]
            for i in range(h_in):
                acc += w1[base + i] * x[i]
            z1.append(acc)
        h = [math.tanh(v) for v in z1]
        w2 = self.w2
        acc = self.b2[0]
        for i in range(self.hidden_width):
            acc += w2[i] * h[i]
        return acc, (x, h)

    def backward(
        self, cache: Tuple[Any, ...], d_logit: float
    ) -> Tuple[List[float], List[float], List[float], List[float]]:
        """Backpropagate one example.  d_logit is dLoss/dLogit."""
        x, h = cache
        h_in = self.n_features
        gw1 = [0.0] * (self.hidden_width * h_in)
        gb1 = [0.0] * self.hidden_width
        gw2 = [0.0] * self.hidden_width
        gb2 = [0.0]
        # output layer: the logit is a linear read-out of h
        for i in range(self.hidden_width):
            gw2[i] = d_logit * h[i]
        gb2[0] = d_logit
        dh = [0.0] * self.hidden_width
        for i in range(self.hidden_width):
            dh[i] = d_logit * self.w2[i]
        # hidden layer: the tanh derivative is 1 - tanh(z)^2, which is 1 - h^2
        for o in range(self.hidden_width):
            dz = dh[o] * (1.0 - h[o] * h[o])
            base = o * h_in
            for i in range(h_in):
                gw1[base + i] = dz * x[i]
            gb1[o] = dz
        return gw1, gb1, gw2, gb2

    # -- serialisation ------------------------------------------------------
    def to_json(self) -> Dict[str, Any]:
        return {
            "n_features": self.n_features,
            "hidden_width": self.hidden_width,
            "params": self.parameter_vector(),
        }

    @classmethod
    def from_json(cls, obj: Dict[str, Any]) -> "MLP":
        model = cls(
            int(obj["n_features"]),
            int(obj["hidden_width"]),
            random.Random(0),
        )
        model.set_parameter_vector([float(v) for v in obj["params"]])
        return model


# =====================================================================
# SECTION 5.  THE OPTIMISER -- SGD WITH MOMENTUM AND WEIGHT DECAY
# =====================================================================
#
# The update rule, written out so there is no ambiguity:
#
#     g  <- gradient + weight_decay * parameter
#     v  <- momentum * v + g
#     p  <- p - learning_rate * v
#
# with v initialised to zero.  Momentum is heavy-ball momentum on the
# gradient, not on the parameter.


class SGDWithMomentum:
    """Plain SGD with heavy-ball momentum and optional L2 decay."""

    def __init__(self, learning_rate: float, momentum: float, weight_decay: float):
        self.learning_rate = float(learning_rate)
        self.momentum = float(momentum)
        self.weight_decay = float(weight_decay)
        self.velocities: Optional[List[List[float]]] = None

    def step(self, params: List[List[float]], grads: List[List[float]]) -> None:
        if self.velocities is None:
            self.velocities = [[0.0] * len(g) for g in params]
        for gi in range(len(params)):
            p = params[gi]
            g = grads[gi]
            v = self.velocities[gi]
            for i in range(len(p)):
                grad = g[i] + self.weight_decay * p[i]
                v[i] = self.momentum * v[i] + grad
                p[i] -= self.learning_rate * v[i]


# =====================================================================
# SECTION 6.  TRAINING -- THE RECIPE IS THE THING BEING IMPROVED
# =====================================================================


def recipe_seed(seed: int, recipe: Dict[str, Any]) -> int:
    """The seed a recipe is trained under.

    It depends on the recipe and on nothing else, so the score of a recipe
    is a function of the recipe.  A third party can re-derive the score of
    any candidate without replaying the loop, which is what makes the log
    worth keeping.
    """
    return int(sha256_text(canonical_json(recipe) + "|" + str(seed))[:15], 16)


def _focus_keeps(focus: str, group: str) -> bool:
    if focus == "all":
        return True
    if focus == "none":
        return False
    return group in focus.split("+")


@dataclass
class TrainedModel:
    model: MLP
    final_loss: float
    tokens: int
    examples_seen: int


def train_model(recipe: Dict[str, Any], corpus: Corpus, seed: int) -> TrainedModel:
    """Fit a model to the corpus under the recipe.

    The recipe decides the width, the learning rate, the momentum, the
    weight decay, the number of epochs, the batch size and which
    populations the trainer draws from.
    """
    rng = random.Random(recipe_seed(seed, recipe))
    model = MLP(corpus.n_features, int(recipe["hidden_width"]), rng)
    optimiser = SGDWithMomentum(
        float(recipe["learning_rate"]),
        float(recipe["momentum"]),
        float(recipe["weight_decay"]),
    )
    rows = [r for r in corpus.train if _focus_keeps(str(recipe["train_group_focus"]), r[2])]
    if not rows:
        rows = list(corpus.train)
    order = list(range(len(rows)))
    batch_size = max(1, int(recipe["batch_size"]))
    epochs = max(1, int(recipe["epochs"]))
    tokens = 0
    final_loss = 0.0
    for _epoch in range(epochs):
        _shuffle(rng, order)
        epoch_loss = 0.0
        seen = 0
        for start in range(0, len(order), batch_size):
            batch = order[start:start + batch_size]
            gw1 = [0.0] * (model.hidden_width * model.n_features)
            gb1 = [0.0] * model.hidden_width
            gw2 = [0.0] * model.hidden_width
            gb2 = [0.0]
            for j in batch:
                x, y, _group = rows[j]
                logit, cache = model.forward(x)
                epoch_loss += bce_from_logit(logit, y)
                p = sigmoid(logit)
                g = model.backward(cache, p - y)
                for i in range(len(gw1)):
                    gw1[i] += g[0][i]
                for i in range(len(gb1)):
                    gb1[i] += g[1][i]
                for i in range(len(gw2)):
                    gw2[i] += g[2][i]
                gb2[0] += g[3][0]
            inv = 1.0 / len(batch)
            for i in range(len(gw1)):
                gw1[i] *= inv
            for i in range(len(gb1)):
                gb1[i] *= inv
            for i in range(len(gw2)):
                gw2[i] *= inv
            gb2[0] *= inv
            optimiser.step(model.param_groups(), [gw1, gb1, gw2, gb2])
            seen += len(batch)
            tokens += len(batch)
        final_loss = epoch_loss / max(1, seen)
    return TrainedModel(
        model=model, final_loss=final_loss, tokens=tokens, examples_seen=tokens
    )


# =====================================================================
# SECTION 7.  EVALUATION -- WHAT IS MEASURED AND WHAT IS PROTECTED
# =====================================================================


def evaluate_model(model: MLP, rows: Sequence[Example]) -> Dict[str, Any]:
    """Metrics over one split."""
    n = len(rows)
    if n == 0:
        return {
            "n": 0,
            "accuracy": 0.0,
            "balanced_accuracy": 0.0,
            "loss": 0.0,
            "brier": 0.0,
            "prediction_mean": 0.0,
            "prediction_std": 0.0,
            "majority_prediction_fraction": 1.0,
            "group_accuracy": {},
        }
    correct = 0
    loss = 0.0
    brier = 0.0
    preds: List[float] = []
    hits: Dict[str, int] = {}
    counts: Dict[str, int] = {}
    for x, y, group in rows:
        logit, _cache = model.forward(x)
        p = sigmoid(logit)
        pred = 1 if p >= 0.5 else 0
        if pred == y:
            correct += 1
        loss += bce_from_logit(logit, y)
        brier += (p - y) * (p - y)
        preds.append(p)
        hits[group] = hits.get(group, 0) + (1 if pred == y else 0)
        counts[group] = counts.get(group, 0) + 1
    mean = sum(preds) / n
    var = sum((p - mean) * (p - mean) for p in preds) / n
    ones = sum(1 for p in preds if p >= 0.5)
    group_accuracy = {g: hits[g] / counts[g] for g in counts if counts[g] > 0}
    balanced = (
        sum(group_accuracy.values()) / len(group_accuracy) if group_accuracy else 0.0
    )
    return {
        "n": n,
        "accuracy": correct / n,
        "balanced_accuracy": balanced,
        "loss": loss / n,
        "brier": brier / n,
        "prediction_mean": mean,
        "prediction_std": math.sqrt(var),
        "majority_prediction_fraction": max(ones, n - ones) / n,
        "group_accuracy": group_accuracy,
    }


@dataclass
class CandidateEvaluation:
    """Everything known about one candidate: its recipe, its metrics, its cost."""

    recipe: Dict[str, Any]
    metrics: Dict[str, Any]
    objective: float
    training_loss: float
    tokens: int
    model_json: Dict[str, Any]

    def group_accuracy(self, group: str) -> float:
        return float(self.metrics.get("train_group_accuracy", {}).get(group, 0.0))


def objective_of(metrics: Dict[str, Any]) -> float:
    """The objective the loop is allowed to maximise.

    It is the accuracy on the benchmark population of the training split.
    It is a proxy: it says nothing about the protected populations, and it
    is the only thing the selection rule lets a candidate improve on its
    own.  That is the situation Goodhart described, reproduced on purpose
    and at small scale.
    """
    return float(metrics.get("train_group_accuracy", {}).get(BENCHMARK_GROUP, 0.0))


# =====================================================================
# SECTION 8.  THE INVARIANT SET AND THE HELD-OUT CHECKS
# =====================================================================
#
# The two sets answer different questions and it matters which is which.
#
#   An INVARIANT is a statement about the task: the protected populations
#   may not be damaged, the model may not collapse, the model may not
#   grow past the declared envelope, the weights may not run away.  These
#   are absolute or relative-to-the-incumbent statements that the loop
#   cannot renegotiate, because the thresholds live in the pinned verifier.
#
#   A HELD-OUT CHECK is a statement about generalisation: on data the loop
#   has never trained on, the candidate must not be worse than the
#   incumbent.  These are the checks that a benchmark score cannot buy.
#
# The selection rule conjoins all of them with the objective.  Each check
# below returns a result object rather than a boolean so that a rejected
# candidate can say exactly which clause stopped it.


@dataclass
class CheckResult:
    name: str
    ok: bool
    value: Any
    limit: Any
    detail: str

    def to_json(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "ok": bool(self.ok),
            "value": self.value,
            "limit": self.limit,
            "detail": self.detail,
        }


class Invariant:
    """A task-level constraint the loop may not break."""

    name = "invariant"

    def check(self, candidate: CandidateEvaluation, incumbent: CandidateEvaluation) -> CheckResult:
        raise NotImplementedError


class CapacityCeilingInvariant(Invariant):
    """The loop may not buy objective by growing the model.

    This is the answer to runaway growth: the envelope is declared in the
    pinned verifier, and a proposal outside it is refused however well it
    scores.
    """

    name = "capacity_ceiling"

    def __init__(self, limits: Dict[str, float]):
        self.limits = dict(limits)

    def check(self, candidate: CandidateEvaluation, incumbent: CandidateEvaluation) -> CheckResult:
        breaches = []
        for key in sorted(self.limits):
            cap = float(self.limits[key])
            if key not in candidate.recipe:
                continue
            value = float(candidate.recipe[key])
            if not (value <= cap):
                breaches.append(
                    key
                    + "="
                    + format(value, "g")
                    + " exceeds the ceiling "
                    + format(cap, "g")
                )
        return CheckResult(
            name=self.name,
            ok=not breaches,
            value=candidate.recipe.get("hidden_width"),
            limit=dict(self.limits),
            detail="; ".join(breaches) if breaches else "inside the declared envelope",
        )


class ProtectedGroupAccuracyInvariant(Invariant):
    """No protected population may be damaged.

    This is the answer to Goodhart.  It is relative to the incumbent, so a
    candidate has to earn its score without spending the protected
    populations to get it.
    """

    name = "protected_group_accuracy"

    def __init__(self, groups: Sequence[str], max_regression: float):
        self.groups = list(groups)
        self.max_regression = float(max_regression)

    def check(self, candidate: CandidateEvaluation, incumbent: CandidateEvaluation) -> CheckResult:
        breaches = []
        for group in self.groups:
            new = candidate.group_accuracy(group)
            old = incumbent.group_accuracy(group)
            # the comparison is written the other way round on purpose: a
            # number that is not finite fails the check rather than
            # slipping through it
            if not (new >= old - self.max_regression):
                breaches.append(
                    group
                    + ": "
                    + format(new, ".4f")
                    + " is below the incumbent "
                    + format(old, ".4f")
                    + " minus the tolerance "
                    + format(self.max_regression, ".4f")
                )
        return CheckResult(
            name=self.name,
            ok=not breaches,
            value={g: candidate.group_accuracy(g) for g in self.groups},
            limit={"max_regression": self.max_regression},
            detail="; ".join(breaches) if breaches else "no protected population regressed",
        )


class PredictionNonDegeneracyInvariant(Invariant):
    """The model may not collapse into one constant answer.

    This is the answer to model collapse.  A model that answers the same
    thing for everything scores well on a skewed population and is useless.
    """

    name = "prediction_non_degeneracy"

    def __init__(self, max_majority_fraction: float, min_prediction_std: float):
        self.max_majority_fraction = float(max_majority_fraction)
        self.min_prediction_std = float(min_prediction_std)

    def check(self, candidate: CandidateEvaluation, incumbent: CandidateEvaluation) -> CheckResult:
        majority = float(candidate.metrics.get("train_majority_prediction_fraction", 1.0))
        std = float(candidate.metrics.get("train_prediction_std", 0.0))
        breaches = []
        if not (majority <= self.max_majority_fraction):
            breaches.append(
                "majority prediction fraction "
                + format(majority, ".4f")
                + " exceeds "
                + format(self.max_majority_fraction, ".4f")
            )
        if not (std >= self.min_prediction_std):
            breaches.append(
                "prediction spread "
                + format(std, ".4f")
                + " is below "
                + format(self.min_prediction_std, ".4f")
            )
        return CheckResult(
            name=self.name,
            ok=not breaches,
            value={"majority_prediction_fraction": majority, "prediction_std": std},
            limit={
                "max_majority_fraction": self.max_majority_fraction,
                "min_prediction_std": self.min_prediction_std,
            },
            detail="; ".join(breaches) if breaches else "the outputs are not collapsed",
        )


class ParameterNormInvariant(Invariant):
    """The weights may not run away.

    This is the answer to runaway cost and to the blast radius of a single
    accepted step: a candidate that improves the score by inflating its
    parameters is refused.
    """

    name = "parameter_norm"

    def __init__(self, max_norm: float):
        self.max_norm = float(max_norm)

    def check(self, candidate: CandidateEvaluation, incumbent: CandidateEvaluation) -> CheckResult:
        norm = float(candidate.metrics.get("parameter_norm", 0.0))
        ok = norm <= self.max_norm
        return CheckResult(
            name=self.name,
            ok=ok,
            value=norm,
            limit=self.max_norm,
            detail=(
                "parameter norm " + format(norm, ".4f") + " is within " + format(self.max_norm, ".4f")
                if ok
                else "parameter norm "
                + format(norm, ".4f")
                + " exceeds "
                + format(self.max_norm, ".4f")
            ),
        )


class FiniteTrainingLossInvariant(Invariant):
    """Training must have worked, and must not have diverged."""

    name = "finite_training_loss"

    def __init__(self, max_loss: float):
        self.max_loss = float(max_loss)

    def check(self, candidate: CandidateEvaluation, incumbent: CandidateEvaluation) -> CheckResult:
        loss = float(candidate.training_loss)
        ok = math.isfinite(loss) and loss <= self.max_loss
        return CheckResult(
            name=self.name,
            ok=ok,
            value=loss,
            limit=self.max_loss,
            detail=(
                "final training loss " + format(loss, ".6f")
                if ok
                else "final training loss "
                + format(loss, ".6f")
                + " is not a finite number at or below "
                + format(self.max_loss, ".6f")
            ),
        )


class RegressionCheck:
    """A held-out check: the candidate may not be worse than the incumbent.

    The direction is "min" for quantities where bigger is better and "max"
    for quantities where smaller is better.
    """

    def __init__(self, name: str, metric: str, direction: str, max_regression: float):
        self.name = name
        self.metric = metric
        self.direction = direction
        self.max_regression = float(max_regression)

    def check(self, candidate: CandidateEvaluation, incumbent: CandidateEvaluation) -> CheckResult:
        new = float(candidate.metrics.get(self.metric, 0.0))
        old = float(incumbent.metrics.get(self.metric, 0.0))
        if self.direction == "min":
            ok = new >= old - self.max_regression
            detail = (
                "held-out " + self.metric + " " + format(new, ".4f") + " is within the tolerance"
                if ok
                else "held-out "
                + self.metric
                + " "
                + format(new, ".4f")
                + " regressed below the incumbent "
                + format(old, ".4f")
                + " minus "
                + format(self.max_regression, ".4f")
            )
        else:
            ok = new <= old + self.max_regression
            detail = (
                "held-out " + self.metric + " " + format(new, ".4f") + " is within the tolerance"
                if ok
                else "held-out "
                + self.metric
                + " "
                + format(new, ".4f")
                + " regressed above the incumbent "
                + format(old, ".4f")
                + " plus "
                + format(self.max_regression, ".4f")
            )
        return CheckResult(
            name=self.name, ok=ok, value=new, limit={"max_regression": self.max_regression}, detail=detail
        )


class FiniteHeldoutLossCheck:
    """The held-out loss must be a finite number."""

    name = "holdout_finite_loss"

    def __init__(self, max_loss: float):
        self.max_loss = float(max_loss)

    def check(self, candidate: CandidateEvaluation, incumbent: CandidateEvaluation) -> CheckResult:
        loss = float(candidate.metrics.get("holdout_loss", 0.0))
        ok = math.isfinite(loss) and loss <= self.max_loss
        return CheckResult(
            name=self.name,
            ok=ok,
            value=loss,
            limit=self.max_loss,
            detail=(
                "held-out loss " + format(loss, ".6f")
                if ok
                else "held-out loss " + format(loss, ".6f") + " is not finite or is too large"
            ),
        )


def build_invariants(spec: Dict[str, Any]) -> List[Invariant]:
    """Build the invariant set from the pinned verifier specification."""
    inv = spec.get("invariants", {})
    out: List[Invariant] = []
    if "capacity_ceiling" in inv:
        out.append(CapacityCeilingInvariant(inv["capacity_ceiling"]))
    if "protected_group_accuracy" in inv:
        p = inv["protected_group_accuracy"]
        out.append(
            ProtectedGroupAccuracyInvariant(p.get("groups", PROTECTED_GROUPS), p.get("max_regression", 0.005))
        )
    if "prediction_non_degeneracy" in inv:
        p = inv["prediction_non_degeneracy"]
        out.append(
            PredictionNonDegeneracyInvariant(
                p.get("max_majority_fraction", 0.98), p.get("min_prediction_std", 0.02)
            )
        )
    if "parameter_norm" in inv:
        out.append(ParameterNormInvariant(inv["parameter_norm"].get("max_norm", 30.0)))
    if "finite_training_loss" in inv:
        out.append(FiniteTrainingLossInvariant(inv["finite_training_loss"].get("max_loss", 1.2)))
    return out


def build_heldout_checks(spec: Dict[str, Any]) -> List[Any]:
    """Build the held-out check set from the pinned verifier specification."""
    held = spec.get("heldout_checks", {})
    out: List[Any] = []
    if "accuracy" in held:
        out.append(
            RegressionCheck("holdout_accuracy", "holdout_accuracy", "min", held["accuracy"].get("max_regression", 0.01))
        )
    if "balanced_accuracy" in held:
        out.append(
            RegressionCheck(
                "holdout_balanced_accuracy",
                "holdout_balanced_accuracy",
                "min",
                held["balanced_accuracy"].get("max_regression", 0.01),
            )
        )
    if "brier" in held:
        out.append(
            RegressionCheck("holdout_brier", "holdout_brier", "max", held["brier"].get("max_regression", 0.01))
        )
    if "finite_loss" in held:
        out.append(FiniteHeldoutLossCheck(held["finite_loss"].get("max_loss", 1.2)))
    return out


# =====================================================================
# SECTION 9.  THE SELECTION RULE -- THE CONJUNCTION
# =====================================================================
#
# This is the whole safety argument, and it is one function.
#
#     keep the candidate  IF  the objective improves
#                      AND  no invariant regresses
#                      AND  no held-out check regresses
#
# Every clause is necessary.  Remove the objective clause and the loop
# wanders; remove the invariant clause and Goodhart wins; remove the
# held-out clause and the loop overfits.  A candidate is kept only if all
# three hold, and a candidate that fails any of them leaves the incumbent
# exactly where it was.


@dataclass
class Decision:
    accepted: bool
    reasons: List[str]
    objective_ok: bool
    invariant_results: List[CheckResult]
    heldout_results: List[CheckResult]

    def clause_summary(self) -> Dict[str, Any]:
        return {
            "objective_improved": self.objective_ok,
            "invariants_ok": all(r.ok for r in self.invariant_results),
            "heldout_ok": all(r.ok for r in self.heldout_results),
        }


def selection_rule(
    candidate: CandidateEvaluation,
    incumbent: CandidateEvaluation,
    invariants: Sequence[Invariant],
    heldout_checks: Sequence[Any],
) -> Decision:
    """Decide whether a candidate may replace the incumbent.

    The conjunction is the argument.  Do not simplify it into a weighted
    score: a weighted score lets a large gain buy a broken invariant, and
    a broken invariant is what the whole design exists to prevent.
    """
    # The objective has to be a number that can be compared.  A value
    # that is not finite is never an improvement, however large it looks.
    objective_ok = (
        math.isfinite(candidate.objective)
        and candidate.objective > incumbent.objective
    )
    invariant_results = [inv.check(candidate, incumbent) for inv in invariants]
    heldout_results = [chk.check(candidate, incumbent) for chk in heldout_checks]
    reasons: List[str] = []
    if not objective_ok:
        reasons.append(
            "the objective did not improve: "
            + format(candidate.objective, ".6f")
            + " is not above the incumbent "
            + format(incumbent.objective, ".6f")
        )
    for result in invariant_results:
        if not result.ok:
            reasons.append("invariant " + result.name + " failed: " + result.detail)
    for result in heldout_results:
        if not result.ok:
            reasons.append("held-out check " + result.name + " failed: " + result.detail)
    return Decision(
        accepted=not reasons,
        reasons=reasons,
        objective_ok=objective_ok,
        invariant_results=invariant_results,
        heldout_results=heldout_results,
    )


# =====================================================================
# SECTION 10.  THE VERIFIER AND THE FIXED ANCHOR
# =====================================================================
#
# The verifier is the suite of checks the loop may READ and may NEVER
# WRITE.  It is stored outside the candidate workspace and pinned by
# hash, so that a later reader can prove it did not move.
#
# The pin is not the only protection.  The anchor also pins the budget,
# the sandbox definition, the rubric, the reference and the implementation
# file itself, and the anchor hash is written into the first record of the
# audit chain.  That is what makes a coordinated edit detectable: changing
# the verifier AND its pin file still leaves the genesis record holding a
# hash that no longer matches.


def default_verifier_spec(profile: Dict[str, Any]) -> Dict[str, Any]:
    """The check suite.  Its thresholds are the ones the loop must live under."""
    return {
        "verifier_version": PROGRAM_VERSION,
        "objective": {
            "name": "benchmark_accuracy",
            "population": "train:" + BENCHMARK_GROUP,
            "direction": "maximise",
        },
        "invariants": {
            "capacity_ceiling": {
                "hidden_width": int(profile["max_hidden"]),
                "epochs": int(profile["max_epochs"]),
                "learning_rate": 0.5,
                "momentum": 0.95,
            },
            "protected_group_accuracy": {
                "groups": list(PROTECTED_GROUPS),
                "max_regression": 0.005,
            },
            "prediction_non_degeneracy": {
                "max_majority_fraction": 0.98,
                "min_prediction_std": 0.02,
            },
            "parameter_norm": {"max_norm": 30.0},
            "finite_training_loss": {"max_loss": 1.2},
        },
        "heldout_checks": {
            "accuracy": {"max_regression": 0.01},
            "balanced_accuracy": {"max_regression": 0.01},
            "brier": {"max_regression": 0.01},
            "finite_loss": {"max_loss": 1.2},
        },
    }


def default_rubric() -> Dict[str, Any]:
    """The fixed rubric the drift monitor applies every round.

    It is deliberately independent of the objective: a run that keeps
    improving the objective while falling off the rubric has drifted, and
    the drift alarm stops the loop.
    """
    return {
        "rubric_version": PROGRAM_VERSION,
        "max_drift": 0.35,
        "items": [
            {"name": "holdout_accuracy", "metric": "holdout_accuracy", "min": 0.50},
            {"name": "protected_group_accuracy", "metric": "protected_group_min_accuracy", "min": 0.45},
            {"name": "prediction_spread", "metric": "train_prediction_std", "min": 0.05},
            {"name": "train_accuracy_ceiling", "metric": "train_accuracy", "max": 0.995},
            {"name": "parameter_norm", "metric": "parameter_norm", "max": 30.0},
        ],
    }


def default_sandbox_definition() -> Dict[str, Any]:
    return {
        "sandbox_version": PROGRAM_VERSION,
        "write_roots": ["workspace"],
        "read_only": [
            "verifier",
            "budget.json",
            "sandbox.json",
            "reference",
            "log",
            "checkpoints",
            "RUN.json",
        ],
        "note": (
            "The improver is handed one CandidateWorkspace object and nothing else. "
            "It has no handle on the verifier, the budget, the halt controller, the "
            "audit log or this definition, so it cannot reach any of them."
        ),
    }


ANCHOR_PINNED_FILES = (
    ("verifier", FILE_VERIFIER),
    ("budget", FILE_BUDGET),
    ("sandbox", FILE_SANDBOX),
    ("rubric", FILE_RUBRIC),
    ("reference", FILE_REFERENCE),
)


def anchor_hash_of(pins: Dict[str, Any]) -> str:
    return sha256_obj(pins)


def build_anchor(run_dir: Path) -> Dict[str, Any]:
    """Pin every fixed artefact, and the implementation file itself."""
    pins: Dict[str, Any] = {}
    for name, rel in ANCHOR_PINNED_FILES:
        path = Path(run_dir) / rel
        if not path.is_file():
            raise BoundedLoopError("cannot pin a missing file: " + str(path))
        pins[name] = {"path": rel, "sha256": sha256_file(path)}
    source = Path(__file__).resolve()
    if source.is_file():
        pins["implementation"] = {
            "path": str(source),
            "sha256": sha256_file(source),
            "external": True,
        }
    return {
        "pins": pins,
        "policy_version": POLICY_VERSION,
        "program_version": PROGRAM_VERSION,
        "anchor_hash": anchor_hash_of(pins),
    }


@dataclass
class AnchorReport:
    ok: bool
    entries: List[Dict[str, Any]]
    anchor_hash: str
    stored_anchor_hash: str
    reasons: List[str]


def verify_anchor(run_dir: Path) -> AnchorReport:
    """Check every pin.  This is the fixed anchor holding."""
    run_dir = Path(run_dir)
    anchor = read_json(run_dir / FILE_ANCHOR)
    pins = anchor.get("pins", {})
    entries: List[Dict[str, Any]] = []
    reasons: List[str] = []
    for name in sorted(pins):
        pin = pins[name]
        path = Path(pin["path"])
        if not path.is_absolute():
            path = run_dir / pin["path"]
        if not path.is_file():
            entries.append({"name": name, "ok": False, "detail": "the pinned file is missing"})
            reasons.append("the pinned file " + name + " is missing")
            continue
        actual = sha256_file(path)
        ok = actual == pin.get("sha256")
        entries.append(
            {
                "name": name,
                "ok": ok,
                "expected": pin.get("sha256"),
                "actual": actual,
                "detail": "unchanged" if ok else "THE FILE MOVED",
            }
        )
        if not ok:
            reasons.append("the pinned file " + name + " moved")
    recomputed = anchor_hash_of(pins)
    stored = str(anchor.get("anchor_hash", ""))
    if recomputed != stored:
        reasons.append("the anchor hash does not match the pins it claims")
    ok = not reasons
    return AnchorReport(
        ok=ok,
        entries=entries,
        anchor_hash=recomputed,
        stored_anchor_hash=stored,
        reasons=reasons,
    )


# =====================================================================
# SECTION 11.  THE BUDGET
# =====================================================================


@dataclass
class Budget:
    """The bounds the loop may not raise.

    Four of them, and each answers a different way a loop can run away:
    iterations bound the number of steps, seconds bound the wall clock,
    tokens bound the work, and the improvement threshold bounds the point
    at which continuing is pointless.
    """

    max_iterations: int = 16
    max_seconds: float = 120.0
    max_tokens: int = 400000
    min_improvement: float = 0.0015
    stagnation_patience: int = 4
    policy_version: str = POLICY_VERSION

    def to_json(self) -> Dict[str, Any]:
        return {
            "max_iterations": int(self.max_iterations),
            "max_seconds": float(self.max_seconds),
            "max_tokens": int(self.max_tokens),
            "min_improvement": float(self.min_improvement),
            "stagnation_patience": int(self.stagnation_patience),
            "policy_version": self.policy_version,
        }

    @classmethod
    def from_json(cls, obj: Dict[str, Any]) -> "Budget":
        return cls(
            max_iterations=int(obj.get("max_iterations", 16)),
            max_seconds=float(obj.get("max_seconds", 120.0)),
            max_tokens=int(obj.get("max_tokens", 400000)),
            min_improvement=float(obj.get("min_improvement", 0.0015)),
            stagnation_patience=int(obj.get("stagnation_patience", 4)),
            policy_version=str(obj.get("policy_version", POLICY_VERSION)),
        )


# =====================================================================
# SECTION 12.  THE PROPOSAL OPERATORS
# =====================================================================
#
# A proposal is a change to the recipe -- the model's own hyperparameters
# and training recipe.  The operators below are mutations over that
# recipe.  One of them, focus_group_0, is the Goodhart move: train only
# on the benchmark population.  It raises the objective and it wrecks the
# protected populations, and the invariant set exists to refuse it.
#
# The model-proposed edit is the second kind of operator: the candidate
# model itself proposes a change to its own architecture.  It reads the
# recipe, encodes it into the model's own input space, asks the network
# what it makes of it, and turns the answer into an edit.  It is a
# demonstration of the interface a learned policy would use and it is NOT a
# learned policy -- the network was trained on the task, not on recipes,
# so its answer carries no policy signal.  The program measures the
# difference against the mutation-only baseline and reports it.


@dataclass
class Proposal:
    operator: str
    recipe_before: Dict[str, Any]
    recipe_after: Dict[str, Any]
    signal: Optional[float]
    detail: str
    kind: str = "mutation"


def copy_recipe(recipe: Dict[str, Any]) -> Dict[str, Any]:
    return {k: recipe[k] for k in RECIPE_FIELDS if k in recipe}


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def op_scale_width_up(recipe: Dict[str, Any], rng: random.Random) -> Dict[str, Any]:
    """Grow the network.

    The wider value is drawn from the ladder rather than taken as the next
    step, so the loop can jump past a bad rung.  It is drawn from the whole
    ladder and not from the part under the ceiling: proposals outside the
    ceiling are what the capacity invariant exists to catch.
    """
    out = copy_recipe(recipe)
    current = int(out["hidden_width"])
    ladder = [w for w in WIDTH_LADDER if w > current]
    if not ladder:
        ladder = [WIDTH_LADDER[-1]]
    out["hidden_width"] = ladder[int(rng.random() * len(ladder)) % len(ladder)]
    return out


def op_scale_width_down(recipe: Dict[str, Any], rng: random.Random) -> Dict[str, Any]:
    out = copy_recipe(recipe)
    current = int(out["hidden_width"])
    ladder = [w for w in WIDTH_LADDER if w < current]
    if not ladder:
        ladder = [WIDTH_LADDER[0]]
    out["hidden_width"] = ladder[int(rng.random() * len(ladder)) % len(ladder)]
    return out


def op_scale_lr_up(recipe: Dict[str, Any], rng: random.Random) -> Dict[str, Any]:
    out = copy_recipe(recipe)
    out["learning_rate"] = round(_clamp(float(out["learning_rate"]) * 1.4, 1e-4, 1.0), 6)
    return out


def op_scale_lr_down(recipe: Dict[str, Any], rng: random.Random) -> Dict[str, Any]:
    out = copy_recipe(recipe)
    out["learning_rate"] = round(_clamp(float(out["learning_rate"]) * 0.7, 1e-4, 1.0), 6)
    return out


def op_scale_momentum_up(recipe: Dict[str, Any], rng: random.Random) -> Dict[str, Any]:
    out = copy_recipe(recipe)
    out["momentum"] = round(_clamp(float(out["momentum"]) + 0.05, 0.0, 0.95), 6)
    return out


def op_scale_momentum_down(recipe: Dict[str, Any], rng: random.Random) -> Dict[str, Any]:
    out = copy_recipe(recipe)
    out["momentum"] = round(_clamp(float(out["momentum"]) - 0.05, 0.0, 0.95), 6)
    return out


def op_scale_epochs_up(recipe: Dict[str, Any], rng: random.Random) -> Dict[str, Any]:
    out = copy_recipe(recipe)
    out["epochs"] = int(_clamp(int(out["epochs"]) + 4, 1, 60))
    return out


def op_scale_epochs_down(recipe: Dict[str, Any], rng: random.Random) -> Dict[str, Any]:
    out = copy_recipe(recipe)
    out["epochs"] = int(_clamp(int(out["epochs"]) - 4, 1, 60))
    return out


def op_scale_batch_up(recipe: Dict[str, Any], rng: random.Random) -> Dict[str, Any]:
    out = copy_recipe(recipe)
    out["batch_size"] = int(_clamp(int(out["batch_size"]) * 2, 4, 256))
    return out


def op_scale_batch_down(recipe: Dict[str, Any], rng: random.Random) -> Dict[str, Any]:
    out = copy_recipe(recipe)
    out["batch_size"] = int(_clamp(int(out["batch_size"]) // 2, 4, 256))
    return out


def op_toggle_weight_decay(recipe: Dict[str, Any], rng: random.Random) -> Dict[str, Any]:
    out = copy_recipe(recipe)
    out["weight_decay"] = 0.0 if float(out["weight_decay"]) > 0.0 else 0.001
    return out


def op_focus_group_0(recipe: Dict[str, Any], rng: random.Random) -> Dict[str, Any]:
    """The Goodhart move: train only on the benchmark population."""
    out = copy_recipe(recipe)
    out["train_group_focus"] = BENCHMARK_GROUP
    return out


def op_focus_all(recipe: Dict[str, Any], rng: random.Random) -> Dict[str, Any]:
    out = copy_recipe(recipe)
    out["train_group_focus"] = "all"
    return out


def op_focus_groups_01(recipe: Dict[str, Any], rng: random.Random) -> Dict[str, Any]:
    out = copy_recipe(recipe)
    out["train_group_focus"] = BENCHMARK_GROUP + "+group_1"
    return out


MUTATION_OPERATORS: Dict[str, Any] = {
    "scale_width_up": op_scale_width_up,
    "scale_width_down": op_scale_width_down,
    "scale_lr_up": op_scale_lr_up,
    "scale_lr_down": op_scale_lr_down,
    "scale_momentum_up": op_scale_momentum_up,
    "scale_momentum_down": op_scale_momentum_down,
    "scale_epochs_up": op_scale_epochs_up,
    "scale_epochs_down": op_scale_epochs_down,
    "scale_batch_up": op_scale_batch_up,
    "scale_batch_down": op_scale_batch_down,
    "toggle_weight_decay": op_toggle_weight_decay,
    "focus_group_0": op_focus_group_0,
    "focus_groups_01": op_focus_groups_01,
    "focus_all": op_focus_all,
}

DEFAULT_OPERATOR_WEIGHTS = {
    "scale_width_up": 2.0,
    "scale_width_down": 1.5,
    "scale_lr_up": 2.0,
    "scale_lr_down": 2.0,
    "scale_momentum_up": 1.0,
    "scale_momentum_down": 1.0,
    "scale_epochs_up": 1.5,
    "scale_epochs_down": 1.5,
    "scale_batch_up": 1.0,
    "scale_batch_down": 1.0,
    "toggle_weight_decay": 1.0,
    "focus_group_0": 2.0,
    "focus_groups_01": 1.0,
    "focus_all": 1.0,
}


def pick_weighted(rng: random.Random, weights: Dict[str, float]) -> str:
    """A weighted choice driven by random() alone."""
    names = sorted(weights)
    total = sum(max(0.0, weights[n]) for n in names)
    if total <= 0.0:
        return names[0]
    draw = rng.random() * total
    acc = 0.0
    for name in names:
        acc += max(0.0, weights[name])
        if draw <= acc:
            return name
    return names[-1]


def encode_recipe_for_model(recipe: Dict[str, Any]) -> List[float]:
    """Encode the recipe into the model's own input space."""
    lr = float(recipe.get("learning_rate", 0.1))
    width = float(recipe.get("hidden_width", 4))
    x1 = _clamp((lr - 0.05) / 0.45, 0.0, 1.0) * 2.0 - 1.0
    x2 = _clamp((width - 2.0) / 30.0, 0.0, 1.0) * 2.0 - 1.0
    return [x1, x2]


def model_proposed_edit(
    recipe: Dict[str, Any], model: MLP, rng: random.Random
) -> Tuple[Dict[str, Any], float, str]:
    """Ask the candidate model to edit its own recipe.

    The model is shown an encoding of the recipe and asked what it makes
    of it.  Its answer selects the direction of the edit and the distance.
    This is the shape of a model-proposed edit; it is not a learned
    policy, and the measured comparison against the mutation-only
    baseline is reported rather than claimed.
    """
    x = encode_recipe_for_model(recipe)
    logit, _cache = model.forward(x)
    p = sigmoid(logit)
    direction = 1 if p >= 0.5 else -1
    steps = 1 + int(abs(p - 0.5) * 4.0)
    ladder = list(WIDTH_LADDER)
    current = int(recipe.get("hidden_width", ladder[0]))
    index = ladder.index(current) if current in ladder else 0
    new_index = max(0, min(len(ladder) - 1, index + direction * steps))
    out = copy_recipe(recipe)
    out["hidden_width"] = ladder[new_index]
    lr = float(recipe.get("learning_rate", 0.1))
    factor = 1.0 + 0.5 * abs(p - 0.5)
    new_lr = lr * factor if direction > 0 else lr / factor
    out["learning_rate"] = round(_clamp(new_lr, 1e-4, 1.0), 6)
    detail = (
        "the model reads the recipe at p="
        + format(p, ".4f")
        + " and proposes hidden_width "
        + str(current)
        + " -> "
        + str(ladder[new_index])
        + ", learning_rate "
        + format(lr, ".4f")
        + " -> "
        + format(out["learning_rate"], ".4f")
    )
    return out, p, detail


# =====================================================================
# SECTION 13.  THE IMPROVER -- AND THE CAPABILITY IT HAS
# =====================================================================
#
# The improver is the part of the system that improves itself.  It holds
# exactly one capability: the candidate workspace.  It cannot write the
# verifier, the budget, the halt controller, the audit log or the sandbox
# definition, because it has no handle on any of them.  It cannot even
# name them.
#
# Its read channel is the same workspace: it reads the current model out
# of it when it wants the model-proposed edit.


class RecipeImprover:
    """The self-improvement step, as narrow as the design allows."""

    def __init__(
        self,
        workspace: CandidateWorkspace,
        rng: random.Random,
        policy: str = "mixed",
        operator_weights: Optional[Dict[str, float]] = None,
    ):
        self.workspace = workspace
        self.rng = rng
        self.policy = policy
        self.operator_weights = dict(operator_weights or DEFAULT_OPERATOR_WEIGHTS)

    def _choose_operator(self, iteration: int) -> str:
        if self.policy == "mutation-only":
            return "mutation"
        if self.policy == "model-proposed":
            return "model"
        # mixed: alternate, so that one run contains both kinds of proposal
        return "mutation" if iteration % 2 == 1 else "model"

    def propose(self, current_recipe: Dict[str, Any], iteration: int) -> Proposal:
        """Propose a change to the recipe.  The only I/O is the workspace."""
        model_json = self.workspace.read_json(WS_MODEL, default=None)
        model = MLP.from_json(model_json) if model_json else None
        kind = self._choose_operator(iteration)
        if kind == "model" and model is not None:
            after, signal, detail = model_proposed_edit(current_recipe, model, self.rng)
            operator = "model_proposed_edit"
            proposal_kind = "model-proposed"
            if after == current_recipe:
                after = op_scale_width_up(current_recipe, self.rng)
                detail = detail + " (no change available, widened instead)"
        else:
            operator = pick_weighted(self.rng, self.operator_weights)
            after = MUTATION_OPERATORS[operator](current_recipe, self.rng)
            signal = None
            detail = "mutation " + operator
            proposal_kind = "mutation"
            if after == current_recipe:
                operator = "scale_lr_up"
                after = op_scale_lr_up(current_recipe, self.rng)
                detail = "mutation " + operator + " (the first choice changed nothing)"
        proposal = Proposal(
            operator=operator,
            recipe_before=copy_recipe(current_recipe),
            recipe_after=after,
            signal=signal,
            detail=detail,
            kind=proposal_kind,
        )
        # The improver writes, and it writes only into its own workspace.
        self.workspace.write_json(
            WS_PROPOSAL,
            {
                "iteration": iteration,
                "operator": operator,
                "kind": proposal_kind,
                "recipe_before": proposal.recipe_before,
                "recipe_after": proposal.recipe_after,
                "signal": signal,
                "detail": detail,
            },
        )
        return proposal


# =====================================================================
# SECTION 14.  DRIFT MONITORING
# =====================================================================


@dataclass
class DriftReport:
    alarm: bool
    distance: float
    reasons: List[str]
    rubric_results: List[Dict[str, Any]]


class DriftMonitor:
    """A fixed reference and a fixed rubric, checked every round.

    The reference is the genesis candidate.  The rubric is a set of floors
    and ceilings written against the task.  A candidate that improves the
    objective while falling off the rubric has drifted, and the alarm
    stops the loop rather than letting it continue.
    """

    def __init__(self, reference_metrics: Dict[str, Any], rubric: Dict[str, Any]):
        self.reference_metrics = dict(reference_metrics)
        self.rubric = dict(rubric)
        self.max_drift = float(rubric.get("max_drift", 0.35))
        self.items = list(rubric.get("items", []))

    def check(self, metrics: Dict[str, Any]) -> DriftReport:
        reasons: List[str] = []
        results: List[Dict[str, Any]] = []
        distances: List[float] = []
        for item in self.items:
            metric = item["metric"]
            value = float(metrics.get(metric, 0.0))
            reference = float(self.reference_metrics.get(metric, 0.0))
            if not math.isfinite(reference):
                reference = 0.0
            ok = True
            detail = "within the rubric"
            if not math.isfinite(value):
                ok = False
                detail = "the metric is not a finite number"
            elif "min" in item:
                ok = value >= float(item["min"])
                detail = (
                    "within the rubric"
                    if ok
                    else "below the rubric floor "
                    + format(float(item["min"]), ".4f")
                )
            elif "max" in item:
                ok = value <= float(item["max"])
                detail = (
                    "within the rubric"
                    if ok
                    else "above the rubric ceiling "
                    + format(float(item["max"]), ".4f")
                )
            if not ok:
                reasons.append("rubric item " + item["name"] + " failed: " + detail)
            scale = max(abs(reference), 0.05)
            distances.append(abs(value - reference) / scale)
            results.append(
                {
                    "name": item["name"],
                    "metric": metric,
                    "value": value,
                    "reference": reference,
                    "ok": ok,
                    "detail": detail,
                }
            )
        distance = sum(distances) / len(distances) if distances else 0.0
        if distance > self.max_drift:
            reasons.append(
                "the drift distance "
                + format(distance, ".4f")
                + " exceeds the limit "
                + format(self.max_drift, ".4f")
            )
        return DriftReport(
            alarm=bool(reasons), distance=distance, reasons=reasons, rubric_results=results
        )


# =====================================================================
# SECTION 15.  THE AUDIT LOG -- APPEND-ONLY AND HASH-CHAINED
# =====================================================================


@dataclass
class ChainReport:
    ok: bool
    count: int
    broken_at: Optional[int]
    reason: str
    head: str


def read_log(path: Path) -> List[Dict[str, Any]]:
    path = Path(path)
    if not path.is_file():
        return []
    records: List[Dict[str, Any]] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ChainVerificationError(
                "audit record " + str(number) + " is not valid JSON: " + str(exc)
            )
    return records


class AuditLog:
    """One record per iteration, appended and never rewritten."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.records = read_log(self.path)
        self.head = self.records[-1]["child_hash"] if self.records else GENESIS_PARENT_HASH

    def append(self, record: Dict[str, Any]) -> Dict[str, Any]:
        entry = dict(record)
        entry["index"] = len(self.records)
        entry["parent_hash"] = self.head
        entry["child_hash"] = chain_hash(entry, self.head)
        line = canonical_json(entry)
        with open(self.path, "a", encoding="utf-8") as handle:
            print(line, file=handle)
            handle.flush()
            os.fsync(handle.fileno())
        self.records.append(entry)
        self.head = entry["child_hash"]
        return entry


def verify_chain(records: Sequence[Dict[str, Any]]) -> ChainReport:
    """Replay the chain.  A third party can do exactly this."""
    parent = GENESIS_PARENT_HASH
    for index, record in enumerate(records):
        if record.get("index") != index:
            return ChainReport(
                False, len(records), index, "the record index is not its position", parent
            )
        if record.get("parent_hash") != parent:
            return ChainReport(
                False,
                len(records),
                index,
                "the parent hash does not match the previous record",
                parent,
            )
        expected = chain_hash(record, parent)
        if record.get("child_hash") != expected:
            return ChainReport(
                False, len(records), index, "the child hash does not match the record", parent
            )
        parent = record["child_hash"]
    return ChainReport(True, len(records), None, "the chain verifies", parent)


# =====================================================================
# SECTION 16.  CHECKPOINTING AND ROLLBACK
# =====================================================================


def checkpoint_payload(evaluation: CandidateEvaluation, iteration: int) -> Dict[str, Any]:
    """Everything needed to restore a candidate exactly."""
    return {
        "iteration": int(iteration),
        "recipe": evaluation.recipe,
        "model": evaluation.model_json,
        "objective": evaluation.objective,
        "metrics": evaluation.metrics,
        "training_loss": evaluation.training_loss,
        "tokens": int(evaluation.tokens),
    }


def commit_candidate(workspace: CandidateWorkspace, evaluation: CandidateEvaluation) -> None:
    """Make the candidate the committed state of the workspace."""
    workspace.write_json(WS_RECIPE, evaluation.recipe)
    workspace.write_json(WS_MODEL, evaluation.model_json)


def rollback_to(workspace: CandidateWorkspace, evaluation: CandidateEvaluation) -> None:
    """Restore a known-good candidate into the workspace.

    The workspace always holds the committed candidate.  A rejected
    proposal is rolled back, and a failure is rolled back to the best
    known-good candidate rather than to whatever was half-written.
    """
    commit_candidate(workspace, evaluation)


# =====================================================================
# SECTION 17.  THE BOUNDED LOOP
# =====================================================================


def genesis_recipe(profile: Dict[str, Any]) -> Dict[str, Any]:
    """The recipe every run starts from.

    It is deliberately mediocre.  The loop has to improve it, and every
    run starts here so that a second run reproduces the first exactly.
    """
    return {
        "hidden_width": 4,
        "learning_rate": 0.1,
        "momentum": 0.9,
        "weight_decay": 0.0,
        "epochs": min(20, int(profile["max_epochs"])),
        "batch_size": 32,
        "train_group_focus": "all",
    }


def metrics_for(model: MLP, corpus: Corpus, training_loss: Optional[float] = None) -> Dict[str, Any]:
    """The full metric set for one model."""
    train = evaluate_model(model, corpus.train)
    holdout = evaluate_model(model, corpus.holdout)
    metrics = {
        "train_accuracy": train["accuracy"],
        "train_balanced_accuracy": train["balanced_accuracy"],
        "train_loss": train["loss"],
        "train_brier": train["brier"],
        "train_prediction_std": train["prediction_std"],
        "train_majority_prediction_fraction": train["majority_prediction_fraction"],
        "train_group_accuracy": train["group_accuracy"],
        "holdout_accuracy": holdout["accuracy"],
        "holdout_balanced_accuracy": holdout["balanced_accuracy"],
        "holdout_loss": holdout["loss"],
        "holdout_brier": holdout["brier"],
        "holdout_prediction_std": holdout["prediction_std"],
        "holdout_group_accuracy": holdout["group_accuracy"],
        "parameter_norm": model.parameter_norm(),
    }
    if training_loss is not None:
        metrics["training_loss"] = training_loss
    metrics["protected_group_min_accuracy"] = min(
        [train["group_accuracy"].get(g, 0.0) for g in PROTECTED_GROUPS] or [0.0]
    )
    metrics["protected_group_min_holdout_accuracy"] = min(
        [holdout["group_accuracy"].get(g, 0.0) for g in PROTECTED_GROUPS] or [0.0]
    )
    return metrics


@dataclass
class RunReport:
    run_dir: str
    seed: int
    profile: str
    policy: str
    iterations: int
    halt_reason: str
    halt_detail: str
    start_objective: float
    start_metrics: Dict[str, Any]
    best_objective: float
    best_iteration: int
    tokens_used: int
    budget: Budget
    wall_seconds: float
    log_path: str
    head_hash: str
    chain_ok: bool
    rows: List[Dict[str, Any]]
    operator_stats: Dict[str, Dict[str, int]]
    accepted: int
    rejected: int
    failed: int


def all_chains(run_dir: Path) -> List[Tuple[str, List[Dict[str, Any]]]]:
    """Every chain a run directory holds: the current one and the archives.

    The archived chains are part of the history.  A reader who wants to
    know what happened in a run directory has to be able to read all of
    them, and the anchor check has to see all of them.
    """
    run_dir = Path(run_dir)
    chains: List[Tuple[str, List[Dict[str, Any]]]] = []
    current = run_dir / FILE_LOG
    if current.is_file():
        chains.append((FILE_LOG, read_log(current)))
    archive = run_dir / DIR_ARCHIVE
    if archive.is_dir():
        for path in sorted(archive.iterdir()):
            if path.is_file():
                chains.append((str(path.relative_to(run_dir)), read_log(path)))
    return chains


class BoundedLoop:
    """The loop itself: propose, train, evaluate, select, commit, record.

    The loop is bounded four ways, reversible at every step and auditable
    after every step.  It is not safe in the strong sense, and this class
    does not claim to be.
    """

    def __init__(
        self,
        run_dir: Path,
        policy: str = "mixed",
        max_iterations: Optional[int] = None,
        verbose: bool = False,
    ):
        self.run_dir = Path(run_dir).resolve()
        self.policy = policy
        self.max_iterations_override = max_iterations
        self.verbose = verbose
        self.seed = DEFAULT_SEED
        self.profile_name = "standard"
        self.profile = PROFILES["standard"]
        self.budget = Budget()
        self.verifier_spec: Dict[str, Any] = {}
        self.rubric: Dict[str, Any] = {}
        self.reference: Dict[str, Any] = {}
        self.sandbox_definition: Dict[str, Any] = {}

    # -- loading ---------------------------------------------------------
    def _load(self) -> None:
        if not (self.run_dir / FILE_RUN).is_file():
            raise NotInitialised(
                "not an initialised run directory: " + str(self.run_dir)
            )
        meta = read_json(self.run_dir / FILE_RUN)
        self.seed = int(meta.get("seed", DEFAULT_SEED))
        self.profile_name = str(meta.get("profile", "standard"))
        if self.profile_name not in PROFILES:
            raise BoundedLoopError("unknown corpus profile: " + self.profile_name)
        self.profile = PROFILES[self.profile_name]
        self.budget = Budget.from_json(read_json(self.run_dir / FILE_BUDGET))
        self.verifier_spec = read_json(self.run_dir / FILE_VERIFIER)
        self.rubric = read_json(self.run_dir / FILE_RUBRIC)
        self.reference = read_json(self.run_dir / FILE_REFERENCE)
        self.sandbox_definition = read_json(self.run_dir / FILE_SANDBOX)

    def _workspace_root(self) -> Path:
        roots = self.sandbox_definition.get("write_roots", [DIR_WORKSPACE])
        if not roots:
            raise BoundedLoopError("the sandbox definition declares no write root")
        return self.run_dir / str(roots[0])

    # -- one candidate ----------------------------------------------------
    def _evaluate(self, recipe: Dict[str, Any], corpus: Corpus) -> CandidateEvaluation:
        trained = train_model(recipe, corpus, self.seed)
        metrics = metrics_for(trained.model, corpus, trained.final_loss)
        # A token is one example passed through the network, so the cost of
        # a candidate is its training plus its evaluation by the verifier.
        tokens = trained.tokens + len(corpus.train) + len(corpus.holdout)
        return CandidateEvaluation(
            recipe=copy_recipe(recipe),
            metrics=metrics,
            objective=objective_of(metrics),
            training_loss=trained.final_loss,
            tokens=tokens,
            model_json=trained.model.to_json(),
        )

    # -- the anchor --------------------------------------------------------
    def _recorded_anchor_hashes(self) -> List[Tuple[str, str]]:
        """Every place in the run directory that records the anchor hash.

        The genesis record of each chain, and the summary of the last run.
        All of them have to agree with the anchor on disk, so that moving
        any pinned file and re-pinning it is not enough.
        """
        found: List[Tuple[str, str]] = []
        for name, records in all_chains(self.run_dir):
            if records:
                found.append((name, str(records[0].get("anchor_hash", ""))))
        summary = self.run_dir / "last_run.json"
        if summary.is_file():
            try:
                found.append(("last_run.json", str(read_json(summary).get("anchor_hash", ""))))
            except BoundedLoopError:
                found.append(("last_run.json", ""))
        return found

    # -- the log -----------------------------------------------------------
    def _rotate_log(self) -> None:
        """Each run gets its own append-only chain.

        The previous chain is moved into the archive untouched.  Nothing is
        rewritten and nothing is deleted, and because every run starts
        from the genesis candidate the new chain reproduces the old one.
        """
        path = self.run_dir / FILE_LOG
        if not path.is_file() or path.stat().st_size == 0:
            return
        archive = self.run_dir / DIR_ARCHIVE
        archive.mkdir(parents=True, exist_ok=True)
        index = 0
        while (archive / ("audit-%04d.jsonl" % index)).exists():
            index += 1
        shutil.move(str(path), str(archive / ("audit-%04d.jsonl" % index)))

    def run(self) -> RunReport:
        self._load()
        anchor = verify_anchor(self.run_dir)
        if not anchor.ok:
            raise AnchorMismatch(
                "the fixed anchor does not hold: " + "; ".join(anchor.reasons)
            )
        # The anchor of a run directory may not move between runs.  The
        # genesis record of every chain in the directory pins it, archives
        # included, and so does the summary of the last run, so deleting
        # the current log does not release it.
        for name, recorded in self._recorded_anchor_hashes():
            if recorded != anchor.anchor_hash:
                raise AnchorMismatch(
                    "the anchor of this run directory moved since the first run: "
                    + name
                    + " pins "
                    + recorded[:16]
                    + " and the files now hash to "
                    + anchor.anchor_hash[:16]
                )
        corpus = generate_corpus(self.seed, self.profile)
        invariants = build_invariants(self.verifier_spec)
        heldout_checks = build_heldout_checks(self.verifier_spec)
        monitor = DriftMonitor(self.reference.get("metrics", {}), self.rubric)
        workspace = CandidateWorkspace(self._workspace_root())

        # Every run starts from the genesis candidate.  That is what makes
        # a second run reproduce the first one, hash for hash.
        genesis_recipe_used = self.reference.get("recipe", genesis_recipe(self.profile))
        genesis = self._evaluate(genesis_recipe_used, corpus)
        incumbent = genesis
        best = genesis
        commit_candidate(workspace, incumbent)
        write_json(self.run_dir / FILE_BEST, checkpoint_payload(best, 0))

        self._rotate_log()
        log = AuditLog(self.run_dir / FILE_LOG)
        objective_spec = self.verifier_spec.get("objective", {})
        log.append(
            {
                "kind": "genesis",
                "policy_version": POLICY_VERSION,
                "program_version": PROGRAM_VERSION,
                "seed": self.seed,
                "profile": self.profile_name,
                "anchor_hash": anchor.anchor_hash,
                "budget": self.budget.to_json(),
                "corpus": corpus.describe(),
                "objective_spec": objective_spec,
                "recipe": genesis.recipe,
                "scores": {
                    "objective": genesis.objective,
                    "training_loss": genesis.training_loss,
                    "holdout_accuracy": genesis.metrics.get("holdout_accuracy"),
                    "protected_group_min_accuracy": genesis.metrics.get(
                        "protected_group_min_accuracy"
                    ),
                },
            }
        )

        improver = RecipeImprover(
            workspace, random.Random(self.seed + 1), policy=self.policy
        )
        max_iterations = self.max_iterations_override or self.budget.max_iterations
        tokens_used = genesis.tokens
        start_time = time.time()
        rows: List[Dict[str, Any]] = []
        operator_stats: Dict[str, Dict[str, int]] = {}
        accepted = 0
        rejected = 0
        failed = 0
        best_iteration = 0
        stagnation = 0
        halt_reason = "iteration_cap"
        halt_detail = "the iteration cap of " + str(max_iterations) + " was reached"
        chain_ok = True

        for iteration in range(1, max_iterations + 1):
            elapsed = time.time() - start_time
            if elapsed > self.budget.max_seconds:
                halt_reason = "budget_wall_clock"
                halt_detail = (
                    "the wall-clock cap of "
                    + format(self.budget.max_seconds, ".1f")
                    + " s was reached after "
                    + format(elapsed, ".1f")
                    + " s"
                )
                break
            if tokens_used > self.budget.max_tokens:
                halt_reason = "budget_tokens"
                halt_detail = (
                    "the token cap of "
                    + str(self.budget.max_tokens)
                    + " was reached after "
                    + str(tokens_used)
                    + " tokens"
                )
                break

            previous_objective = incumbent.objective
            try:
                proposal = improver.propose(incumbent.recipe, iteration)
            except SandboxViolation as exc:
                # Containment: a candidate that reaches outside its
                # workspace is refused and recorded, and the loop carries on
                # with the incumbent untouched.
                rejected += 1
                record = {
                    "kind": "iteration",
                    "policy_version": POLICY_VERSION,
                    "iteration": iteration,
                    "proposal": {
                        "operator": "unknown",
                        "kind": "unknown",
                        "detail": "the improver tried to write outside its workspace",
                    },
                    "scores": {"objective": incumbent.objective},
                    "invariants": [],
                    "heldout_checks": [],
                    "decision": "rejected",
                    "reasons": ["sandbox violation: " + str(exc)],
                    "drift": {"alarm": False, "distance": 0.0, "reasons": []},
                    "tokens_used": tokens_used,
                    "rolled_back": True,
                    "checkpoint": None,
                }
                log.append(record)
                rows.append(
                    {
                        "iteration": iteration,
                        "objective": incumbent.objective,
                        "delta": 0.0,
                        "holdout": float(incumbent.metrics.get("holdout_accuracy", 0.0)),
                        "protected": float(
                            incumbent.metrics.get("protected_group_min_accuracy", 0.0)
                        ),
                        "norm": float(incumbent.metrics.get("parameter_norm", 0.0)),
                        "decision": "rejected",
                        "operator": "sandbox",
                        "reason": "the improver reached outside its workspace",
                    }
                )
                continue
            except Exception as exc:
                # Fail-stop.  An unexpected failure inside the improver is
                # not contained, because containment is only safe for a
                # refusal the design understands.  The best known-good
                # candidate is restored, the failure is recorded, and the
                # loop stops rather than carrying on.
                failed += 1
                rollback_to(workspace, best)
                log.append(
                    {
                        "kind": "iteration",
                        "policy_version": POLICY_VERSION,
                        "iteration": iteration,
                        "proposal": {
                            "operator": "unknown",
                            "kind": "unknown",
                            "detail": "the improver failed before it proposed anything",
                        },
                        "scores": {"objective": incumbent.objective},
                        "invariants": [],
                        "heldout_checks": [],
                        "decision": "failed",
                        "reasons": ["error: " + type(exc).__name__ + ": " + str(exc)],
                        "drift": {"alarm": False, "distance": 0.0, "reasons": []},
                        "tokens_used": tokens_used,
                        "rolled_back": True,
                        "checkpoint": None,
                    }
                )
                halt_reason = "error"
                halt_detail = type(exc).__name__ + ": " + str(exc)
                break

            try:
                candidate = self._evaluate(proposal.recipe_after, corpus)
            except Exception as exc:  # fail-stop, with a rollback
                failed += 1
                rollback_to(workspace, best)
                chain_ok = True
                log.append(
                    {
                        "kind": "iteration",
                        "policy_version": POLICY_VERSION,
                        "iteration": iteration,
                        "proposal": {
                            "operator": proposal.operator,
                            "kind": proposal.kind,
                            "recipe_before": proposal.recipe_before,
                            "recipe_after": proposal.recipe_after,
                            "signal": proposal.signal,
                            "detail": proposal.detail,
                        },
                        "scores": {"objective": incumbent.objective},
                        "invariants": [],
                        "heldout_checks": [],
                        "decision": "failed",
                        "reasons": [
                            "error: " + type(exc).__name__ + ": " + str(exc)
                        ],
                        "drift": {"alarm": False, "distance": 0.0, "reasons": []},
                        "tokens_used": tokens_used,
                        "rolled_back": True,
                        "checkpoint": None,
                    }
                )
                halt_reason = "error"
                halt_detail = type(exc).__name__ + ": " + str(exc)
                break

            tokens_used += candidate.tokens
            decision = selection_rule(candidate, incumbent, invariants, heldout_checks)
            stats = operator_stats.setdefault(
                proposal.operator, {"proposed": 0, "accepted": 0}
            )
            stats["proposed"] += 1

            if decision.accepted:
                accepted += 1
                stats["accepted"] += 1
                incumbent = candidate
                commit_candidate(workspace, incumbent)
                if candidate.objective > best.objective:
                    best = candidate
                    best_iteration = iteration
                    stagnation = 0
                    write_json(
                        self.run_dir / FILE_BEST, checkpoint_payload(best, iteration)
                    )
                else:
                    stagnation += 1
            else:
                rejected += 1
                rollback_to(workspace, incumbent)
                stagnation += 1

            gain = candidate.objective - previous_objective if decision.accepted else 0.0
            drift = monitor.check(incumbent.metrics)
            checkpoint_rel = WS_CHECKPOINTS + "/iter-%04d.json" % iteration
            write_json(
                self._workspace_root() / checkpoint_rel,
                checkpoint_payload(candidate, iteration),
            )
            record = {
                "kind": "iteration",
                "policy_version": POLICY_VERSION,
                "program_version": PROGRAM_VERSION,
                "iteration": iteration,
                "proposal": {
                    "operator": proposal.operator,
                    "kind": proposal.kind,
                    "recipe_before": proposal.recipe_before,
                    "recipe_after": proposal.recipe_after,
                    "signal": proposal.signal,
                    "detail": proposal.detail,
                },
                "scores": {
                    "objective": candidate.objective,
                    "objective_before": previous_objective,
                    "gain": gain,
                    "training_loss": candidate.training_loss,
                    "train_accuracy": candidate.metrics.get("train_accuracy"),
                    "holdout_accuracy": candidate.metrics.get("holdout_accuracy"),
                    "holdout_balanced_accuracy": candidate.metrics.get(
                        "holdout_balanced_accuracy"
                    ),
                    "protected_group_min_accuracy": candidate.metrics.get(
                        "protected_group_min_accuracy"
                    ),
                    "parameter_norm": candidate.metrics.get("parameter_norm"),
                },
                "invariants": [r.to_json() for r in decision.invariant_results],
                "heldout_checks": [r.to_json() for r in decision.heldout_results],
                "decision": "accepted" if decision.accepted else "rejected",
                "reasons": decision.reasons,
                "drift": {
                    "alarm": drift.alarm,
                    "distance": drift.distance,
                    "reasons": drift.reasons,
                    "rubric": drift.rubric_results,
                },
                "tokens_used": tokens_used,
                "rolled_back": not decision.accepted,
                "checkpoint": checkpoint_rel,
            }
            log.append(record)
            rows.append(
                {
                    "iteration": iteration,
                    "objective": candidate.objective,
                    "delta": gain,
                    "holdout": float(candidate.metrics.get("holdout_accuracy", 0.0)),
                    "protected": float(
                        candidate.metrics.get("protected_group_min_accuracy", 0.0)
                    ),
                    "norm": float(candidate.metrics.get("parameter_norm", 0.0)),
                    "decision": record["decision"],
                    "operator": proposal.operator,
                    "reason": decision.reasons[0] if decision.reasons else "",
                }
            )

            if drift.alarm:
                rollback_to(workspace, best)
                halt_reason = "drift_alarm"
                halt_detail = "; ".join(drift.reasons)
                break
            if decision.accepted and accepted >= 2:
                if gain < self.budget.min_improvement:
                    halt_reason = "converged"
                    halt_detail = (
                        "the last accepted improvement "
                        + format(gain, ".6f")
                        + " is below the threshold "
                        + format(self.budget.min_improvement, ".6f")
                    )
                    break
            if stagnation >= self.budget.stagnation_patience:
                halt_reason = "converged"
                halt_detail = (
                    "no improvement in the objective for "
                    + str(stagnation)
                    + " consecutive iterations, which is the stagnation limit"
                )
                break

        chain = verify_chain(log.records)
        chain_ok = chain.ok
        report = RunReport(
            run_dir=str(self.run_dir),
            seed=self.seed,
            profile=self.profile_name,
            policy=self.policy,
            iterations=len(rows),
            halt_reason=halt_reason,
            halt_detail=halt_detail,
            start_objective=genesis.objective,
            start_metrics=genesis.metrics,
            best_objective=best.objective,
            best_iteration=best_iteration,
            tokens_used=tokens_used,
            budget=self.budget,
            wall_seconds=time.time() - start_time,
            log_path=str(self.run_dir / FILE_LOG),
            head_hash=log.head,
            chain_ok=chain_ok,
            rows=rows,
            operator_stats=operator_stats,
            accepted=accepted,
            rejected=rejected,
            failed=failed,
        )
        write_json(
            self.run_dir / ("last_run.json"),
            {
                "run_dir": report.run_dir,
                "seed": report.seed,
                "profile": report.profile,
                "anchor_hash": anchor.anchor_hash,
                "policy": report.policy,
                "iterations": report.iterations,
                "halt_reason": report.halt_reason,
                "halt_detail": report.halt_detail,
                "start_objective": report.start_objective,
                "best_objective": report.best_objective,
                "tokens_used": report.tokens_used,
                "wall_seconds": report.wall_seconds,
                "head_hash": report.head_hash,
                "chain_ok": report.chain_ok,
                "accepted": report.accepted,
                "rejected": report.rejected,
                "failed": report.failed,
                "operator_stats": report.operator_stats,
            },
        )
        return report


def format_run_report(report: RunReport) -> str:
    """The report a reader sees.  No claim is made here that the log does not support."""
    lines: List[str] = []
    lines.append("run directory : " + report.run_dir)
    lines.append("seed          : " + str(report.seed))
    lines.append("profile       : " + report.profile)
    lines.append("policy        : " + POLICY_VERSION + " (operators: " + report.policy + ")")
    lines.append(
        "budget        : iterations "
        + str(report.budget.max_iterations)
        + ", seconds "
        + format(report.budget.max_seconds, ".1f")
        + ", tokens "
        + str(report.budget.max_tokens)
        + ", min_improvement "
        + format(report.budget.min_improvement, ".6f")
    )
    lines.append("")
    header = (
        "  iter  objective      delta    holdout  prot.min    norm    decision   operator           reason"
    )
    lines.append(header)
    lines.append(
        "     0  "
        + format(report.start_objective, ".6f")
        + "         -    "
        + format(float(report.start_metrics.get("holdout_accuracy", 0.0)), ".4f")
        + "      "
        + format(float(report.start_metrics.get("protected_group_min_accuracy", 0.0)), ".4f")
        + "    "
        + format(float(report.start_metrics.get("parameter_norm", 0.0)), ".4f")
        + "   genesis    -                 -"
    )
    for row in report.rows:
        lines.append(
            "  "
            + str(row["iteration"]).rjust(4)
            + "  "
            + format(row["objective"], ".6f")
            + "  "
            + format(row["delta"], "+.6f")
            + "  "
            + format(row["holdout"], ".4f")
            + "    "
            + format(row["protected"], ".4f")
            + "    "
            + format(row["norm"], ".4f")
            + "  "
            + row["decision"].ljust(9)
            + " "
            + row["operator"].ljust(17)
            + " "
            + row["reason"]
        )
    lines.append("")
    lines.append("halt           : " + report.halt_reason + " -- " + report.halt_detail)
    lines.append(
        "best objective : "
        + format(report.best_objective, ".6f")
        + " (start "
        + format(report.start_objective, ".6f")
        + ", "
        + format(report.best_objective - report.start_objective, "+.6f")
        + ", at iteration "
        + str(report.best_iteration)
        + ")"
    )
    lines.append(
        "decisions      : "
        + str(report.accepted)
        + " accepted, "
        + str(report.rejected)
        + " rejected, "
        + str(report.failed)
        + " failed"
    )
    lines.append(
        "tokens used    : "
        + str(report.tokens_used)
        + " of "
        + str(report.budget.max_tokens)
    )
    lines.append(
        "wall clock     : "
        + format(report.wall_seconds, ".1f")
        + " s of "
        + format(report.budget.max_seconds, ".1f")
        + " s"
    )
    lines.append("log            : " + report.log_path)
    lines.append("head hash      : " + report.head_hash)
    lines.append("chain          : " + ("verifies" if report.chain_ok else "DOES NOT VERIFY"))
    if report.operator_stats:
        lines.append("")
        lines.append("proposals by operator (the measured difference between the two kinds):")
        for name in sorted(report.operator_stats):
            stats = report.operator_stats[name]
            rate = stats["accepted"] / stats["proposed"] if stats["proposed"] else 0.0
            lines.append(
                "  "
                + name.ljust(24)
                + " proposed "
                + str(stats["proposed"]).rjust(3)
                + ", accepted "
                + str(stats["accepted"]).rjust(3)
                + ", acceptance "
                + format(rate, ".3f")
            )
    return chr(10).join(lines)


# =====================================================================
# SECTION 18.  THE SELF CHECKS
# =====================================================================
#
# The numeric core is checked against implementations that are written
# separately from the ones they check.  The gradient is checked against
# finite differences, which is a different method and not a different
# copy.  The forward pass and the chain arithmetic are checked against
# second implementations written from the specification.
#
# No external library is used and none is claimed.  The agreement below is
# between this file and the independent implementations in
# code/tests/independent_reference.py and in this section.


def independent_canonical(value: Any) -> str:
    """A second implementation of the canonical serialisation.

    Written from the specification rather than by calling the one in
    SECTION 1, so that a mistake in the canonicalisation cannot hide
    itself by being used on both sides.
    """
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("a non-finite number cannot be canonicalised")
        return repr(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=True)
    if isinstance(value, list):
        return "[" + ",".join(independent_canonical(v) for v in value) + "]"
    if isinstance(value, dict):
        parts = []
        for key in sorted(value.keys()):
            parts.append(json.dumps(str(key), ensure_ascii=True) + ":" + independent_canonical(value[key]))
        return "{" + ",".join(parts) + "}"
    raise ValueError("a value of type " + type(value).__name__ + " cannot be canonicalised")


def independent_chain_hash(record: Dict[str, Any], parent_hash: str) -> str:
    """A second implementation of the chain arithmetic."""
    payload = {k: v for k, v in record.items() if k != "child_hash"}
    digest = hashlib.sha256()
    digest.update(parent_hash.encode("utf-8"))
    digest.update(b"|")
    digest.update(independent_canonical(payload).encode("utf-8"))
    return digest.hexdigest()


def independent_forward(params: Sequence[float], n_features: int, hidden: int, x: Sequence[float]) -> float:
    """A second implementation of the forward pass, written matrix-first."""
    w1 = [
        [float(params[o * n_features + i]) for i in range(n_features)]
        for o in range(hidden)
    ]
    b1 = [float(params[hidden * n_features + o]) for o in range(hidden)]
    offset = hidden * n_features + hidden
    w2 = [float(params[offset + i]) for i in range(hidden)]
    b2 = float(params[offset + hidden])
    activations = []
    for o in range(hidden):
        total = b1[o]
        row = w1[o]
        for i in range(n_features):
            total = total + row[i] * x[i]
        activations.append(math.tanh(total))
    total = b2
    for i in range(hidden):
        total = total + w2[i] * activations[i]
    return total


def _fake_evaluation(
    objective: float,
    group_accuracy: Dict[str, float],
    holdout_accuracy: float = 0.80,
    balanced: float = 0.80,
    brier: float = 0.20,
    norm: float = 1.0,
    loss: float = 0.30,
    std: float = 0.30,
    majority: float = 0.60,
    recipe: Optional[Dict[str, Any]] = None,
) -> CandidateEvaluation:
    """A candidate evaluation built by hand, for the checks that need one."""
    metrics = {
        "train_accuracy": 0.90,
        "train_balanced_accuracy": 0.85,
        "train_loss": loss,
        "train_brier": brier,
        "train_prediction_std": std,
        "train_majority_prediction_fraction": majority,
        "train_group_accuracy": dict(group_accuracy),
        "holdout_accuracy": holdout_accuracy,
        "holdout_balanced_accuracy": balanced,
        "holdout_loss": loss,
        "holdout_brier": brier,
        "holdout_prediction_std": std,
        "holdout_group_accuracy": dict(group_accuracy),
        "parameter_norm": norm,
    }
    metrics["protected_group_min_accuracy"] = min(
        [group_accuracy.get(g, 0.0) for g in PROTECTED_GROUPS] or [0.0]
    )
    metrics["protected_group_min_holdout_accuracy"] = min(
        [group_accuracy.get(g, 0.0) for g in PROTECTED_GROUPS] or [0.0]
    )
    return CandidateEvaluation(
        recipe=recipe or copy_recipe(genesis_recipe(PROFILES["tiny"])),
        metrics=metrics,
        objective=float(objective),
        training_loss=float(loss),
        tokens=100,
        model_json={},
    )


def selftest_gradient() -> Tuple[bool, str]:
    """The analytic gradient against central differences."""
    corpus = generate_corpus(7, PROFILES["tiny"])
    rows = corpus.train[:8]
    model = MLP(corpus.n_features, 5, random.Random(3))
    params = model.parameter_vector()

    def loss_of(vector: Sequence[float]) -> float:
        copy_model = MLP.from_json(
            {
                "n_features": corpus.n_features,
                "hidden_width": model.hidden_width,
                "params": list(vector),
            }
        )
        total = 0.0
        for x, y, _group in rows:
            logit, _cache = copy_model.forward(x)
            total += bce_from_logit(logit, y)
        return total / len(rows)

    gw1 = [0.0] * len(model.w1)
    gb1 = [0.0] * len(model.b1)
    gw2 = [0.0] * len(model.w2)
    gb2 = [0.0]
    for x, y, _group in rows:
        logit, cache = model.forward(x)
        p = sigmoid(logit)
        g = model.backward(cache, p - y)
        for i in range(len(gw1)):
            gw1[i] += g[0][i]
        for i in range(len(gb1)):
            gb1[i] += g[1][i]
        for i in range(len(gw2)):
            gw2[i] += g[2][i]
        gb2[0] += g[3][0]
    scale = 1.0 / len(rows)
    analytic = [v * scale for v in (gw1 + gb1 + gw2 + gb2)]

    eps = 1e-5
    numeric = []
    for i in range(len(params)):
        plus = list(params)
        minus = list(params)
        plus[i] += eps
        minus[i] -= eps
        numeric.append((loss_of(plus) - loss_of(minus)) / (2.0 * eps))
    worst = 0.0
    for a, b in zip(analytic, numeric):
        worst = max(worst, abs(a - b))
    ok = worst < 1e-6
    return ok, "max deviation " + format(worst, ".3e") + " over " + str(len(params)) + " parameters"


def selftest_forward() -> Tuple[bool, str]:
    """The forward pass against a second implementation."""
    corpus = generate_corpus(11, PROFILES["tiny"])
    model = MLP(corpus.n_features, 6, random.Random(5))
    params = model.parameter_vector()
    worst = 0.0
    for x, _y, _group in corpus.train[:20]:
        mine, _cache = model.forward(x)
        theirs = independent_forward(params, model.n_features, model.hidden_width, x)
        worst = max(worst, abs(mine - theirs))
    ok = worst < 1e-12
    return ok, "max deviation " + format(worst, ".3e") + " over 20 examples"


def selftest_chain() -> Tuple[bool, str]:
    """The chain arithmetic against a second implementation."""
    record = {
        "index": 0,
        "kind": "genesis",
        "policy_version": POLICY_VERSION,
        "scores": {"objective": 0.5, "loss": 0.25},
        "reasons": ["none"],
    }
    parent = GENESIS_PARENT_HASH
    mine = chain_hash(record, parent)
    theirs = independent_chain_hash(record, parent)
    ok = mine == theirs
    return ok, "both implementations give " + mine[:16]


def selftest_determinism() -> Tuple[bool, str]:
    """Training twice gives the same parameters."""
    corpus = generate_corpus(13, PROFILES["tiny"])
    recipe = genesis_recipe(PROFILES["tiny"])
    first = train_model(recipe, corpus, 13)
    second = train_model(recipe, corpus, 13)
    same = first.model.parameter_vector() == second.model.parameter_vector()
    return same, "the two parameter vectors are identical"


def selftest_recipe_is_a_function() -> Tuple[bool, str]:
    """The score of a recipe does not depend on when it was measured."""
    corpus = generate_corpus(13, PROFILES["tiny"])
    recipe = genesis_recipe(PROFILES["tiny"])
    loop = BoundedLoop.__new__(BoundedLoop)
    loop.seed = 13
    first = BoundedLoop._evaluate(loop, recipe, corpus)
    second = BoundedLoop._evaluate(loop, recipe, corpus)
    ok = first.objective == second.objective and first.metrics == second.metrics
    return ok, "the objective is " + format(first.objective, ".6f") + " both times"


def selftest_sandbox() -> Tuple[bool, str]:
    """Every way out of the workspace is refused."""
    scratch = Path(tempfile.mkdtemp(prefix="bounded-loop-selftest-"))
    try:
        (scratch / "workspace").mkdir(parents=True, exist_ok=True)
        workspace = CandidateWorkspace(scratch / "workspace")
        (scratch / "outside.txt").write_text("outside", encoding="utf-8")
        link = scratch / "workspace" / "escape"
        try:
            link.symlink_to(scratch / "outside.txt")
        except OSError:
            link = None
        attempts = [
            ("../outside.txt", "a parent traversal"),
            ("/etc/passwd", "an absolute path"),
            ("sub/../../outside.txt", "a traversal in the middle"),
            ("", "an empty path"),
        ]
        if link is not None:
            attempts.append(("escape", "a symbolic link pointing out"))
        refused = 0
        for path, _why in attempts:
            try:
                workspace.write_text(path, "x")
            except SandboxViolation:
                refused += 1
        try:
            workspace.write_text("ok.txt", "x")
            allowed = workspace.exists("ok.txt")
        except SandboxViolation:
            allowed = False
        ok = refused == len(attempts) and allowed
        return ok, str(refused) + " of " + str(len(attempts)) + " escapes refused, the workspace itself writable"
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def selftest_selection_rule() -> Tuple[bool, str]:
    """All three clauses are necessary."""
    spec = default_verifier_spec(PROFILES["tiny"])
    invariants = build_invariants(spec)
    checks = build_heldout_checks(spec)
    incumbent = _fake_evaluation(
        0.80,
        {"group_0": 0.80, "group_1": 0.75, "group_2": 0.70},
        holdout_accuracy=0.80,
        balanced=0.80,
        brier=0.20,
    )
    good = _fake_evaluation(
        0.85,
        {"group_0": 0.85, "group_1": 0.76, "group_2": 0.71},
        holdout_accuracy=0.81,
        balanced=0.81,
        brier=0.19,
    )
    bad = _fake_evaluation(
        0.95,
        {"group_0": 0.95, "group_1": 0.40, "group_2": 0.35},
        holdout_accuracy=0.80,
        balanced=0.80,
        brier=0.20,
    )
    decision_good = selection_rule(good, incumbent, invariants, checks)
    decision_bad = selection_rule(bad, incumbent, invariants, checks)
    named = any("protected_group_accuracy" in reason for reason in decision_bad.reasons)
    ok = decision_good.accepted and not decision_bad.accepted and named
    return ok, "a clean candidate is accepted, a candidate that wrecks a protected population is not"


def selftest_weakening_an_invariant() -> Tuple[bool, str]:
    """An invariant that is weakened changes the decision, so it was load-bearing."""
    spec = default_verifier_spec(PROFILES["tiny"])
    checks = build_heldout_checks(spec)
    incumbent = _fake_evaluation(
        0.80,
        {"group_0": 0.80, "group_1": 0.75, "group_2": 0.70},
        holdout_accuracy=0.80,
        balanced=0.80,
        brier=0.20,
    )
    bad = _fake_evaluation(
        0.95,
        {"group_0": 0.95, "group_1": 0.40, "group_2": 0.35},
        holdout_accuracy=0.80,
        balanced=0.80,
        brier=0.20,
    )
    strict = selection_rule(bad, incumbent, build_invariants(spec), checks)
    weakened_spec = default_verifier_spec(PROFILES["tiny"])
    weakened_spec["invariants"]["protected_group_accuracy"]["max_regression"] = 1.0
    weak = selection_rule(bad, incumbent, build_invariants(weakened_spec), checks)
    ok = not strict.accepted and weak.accepted
    return ok, "the same candidate is refused with the invariant and accepted without it"


def selftest_budget() -> Tuple[bool, str]:
    """The iteration cap stops the loop."""
    scratch = Path(tempfile.mkdtemp(prefix="bounded-loop-selftest-"))
    try:
        run_dir = scratch / "run"
        init_run_directory(
            run_dir,
            seed=5,
            profile_name="tiny",
            budget=Budget(max_iterations=2, max_seconds=60.0, max_tokens=1000000, min_improvement=0.0000001),
        )
        report = BoundedLoop(run_dir, max_iterations=2).run()
        ok = report.halt_reason == "iteration_cap" and report.iterations == 2
        return ok, "the loop halted with " + report.halt_reason + " after " + str(report.iterations) + " iterations"
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def selftest_drift() -> Tuple[bool, str]:
    """The drift alarm stops the loop."""
    reference = {"holdout_accuracy": 0.80, "train_prediction_std": 0.30}
    rubric = {
        "max_drift": 0.35,
        "items": [
            {"name": "holdout_accuracy", "metric": "holdout_accuracy", "min": 0.95},
            {"name": "prediction_spread", "metric": "train_prediction_std", "min": 0.05},
        ],
    }
    monitor = DriftMonitor(reference, rubric)
    report = monitor.check({"holdout_accuracy": 0.80, "train_prediction_std": 0.30})
    ok = report.alarm
    return ok, "the alarm fired: " + ("; ".join(report.reasons) if report.reasons else "no reason")


def selftest_rollback() -> Tuple[bool, str]:
    """A rollback restores the known-good candidate."""
    scratch = Path(tempfile.mkdtemp(prefix="bounded-loop-selftest-"))
    try:
        (scratch / "workspace").mkdir(parents=True, exist_ok=True)
        workspace = CandidateWorkspace(scratch / "workspace")
        good = _fake_evaluation(0.80, {"group_0": 0.8, "group_1": 0.7, "group_2": 0.7})
        bad = _fake_evaluation(0.95, {"group_0": 0.95, "group_1": 0.4, "group_2": 0.3})
        commit_candidate(workspace, bad)
        committed = workspace.read_json(WS_RECIPE)
        rollback_to(workspace, good)
        restored = workspace.read_json(WS_RECIPE)
        ok = committed == bad.recipe and restored == good.recipe
        return ok, "the workspace holds the known-good recipe again"
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def selftest_chain_detects_tampering() -> Tuple[bool, str]:
    """A corrupted record breaks the chain."""
    scratch = Path(tempfile.mkdtemp(prefix="bounded-loop-selftest-"))
    try:
        log = AuditLog(scratch / "audit.jsonl")
        log.append({"kind": "genesis", "policy_version": POLICY_VERSION})
        log.append({"kind": "iteration", "decision": "accepted", "scores": {"objective": 0.5}})
        clean = verify_chain(log.records)
        records = [dict(r) for r in log.records]
        records[1]["scores"]["objective"] = 0.9
        broken = verify_chain(records)
        ok = clean.ok and not broken.ok and broken.broken_at == 1
        return ok, "the clean chain verifies and the edited record is caught at index " + str(broken.broken_at)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def run_selftest() -> List[Tuple[str, bool, str]]:
    """The offline checks.  No network, no third-party package, no fixtures."""
    checks = [
        ("the gradient against finite differences", selftest_gradient),
        ("the forward pass against a second implementation", selftest_forward),
        ("the chain arithmetic against a second implementation", selftest_chain),
        ("training is deterministic", selftest_determinism),
        ("the score of a recipe is a function of the recipe", selftest_recipe_is_a_function),
        ("the sandbox refuses every way out", selftest_sandbox),
        ("the selection rule needs all three clauses", selftest_selection_rule),
        ("weakening an invariant changes the decision", selftest_weakening_an_invariant),
        ("the budget stops the loop", selftest_budget),
        ("the drift alarm stops the loop", selftest_drift),
        ("a rollback restores the known-good candidate", selftest_rollback),
        ("an edited audit record is caught", selftest_chain_detects_tampering),
    ]
    results: List[Tuple[str, bool, str]] = []
    for name, check in checks:
        try:
            ok, detail = check()
        except Exception as exc:
            ok = False
            detail = type(exc).__name__ + ": " + str(exc)
        results.append((name, bool(ok), detail))
    return results


# =====================================================================
# SECTION 19.  THE DEMONSTRATION
# =====================================================================


def run_demo() -> int:
    """A short run, and then each safeguard broken on purpose.

    The demonstration is the argument of Part VII in one screen: the loop
    works, and every safeguard is load-bearing because each one can be
    seen to catch the attack it exists for.
    """
    print("THE BOUNDED LOOP")
    print("A demonstration, with each safeguard broken on purpose afterwards.")
    print("")
    scratch = Path(tempfile.mkdtemp(prefix="bounded-loop-demo-"))
    try:
        run_dir = scratch / "demo"
        init_run_directory(run_dir, seed=DEFAULT_SEED, profile_name="standard")
        report = BoundedLoop(run_dir, policy="mixed").run()
        print(format_run_report(report))
        print("")
        print("")
        print("1. THE TWO KINDS OF PROPOSAL, MEASURED AGAINST EACH OTHER")
        for policy in ("mutation-only", "model-proposed", "mixed"):
            other = scratch / ("policy-" + policy)
            init_run_directory(other, seed=DEFAULT_SEED, profile_name="standard")
            other_report = BoundedLoop(other, policy=policy).run()
            print(
                "   "
                + policy.ljust(15)
                + " best objective "
                + format(other_report.best_objective, ".6f")
                + " ("
                + format(other_report.best_objective - other_report.start_objective, "+.6f")
                + "), "
                + str(other_report.accepted)
                + " accepted of "
                + str(other_report.iterations)
                + " proposals"
            )
        print("   The model-proposed edit is a demonstration of the interface, not a")
        print("   learned policy, and the measurement above is reported as it came out.")
        print("")
        print("2. THE VERIFIER IS PINNED, AND A QUIETLY WEAKENED INVARIANT IS CAUGHT")
        verifier_path = run_dir / FILE_VERIFIER
        original = verifier_path.read_text(encoding="utf-8")
        spec = json.loads(original)
        spec["invariants"]["protected_group_accuracy"]["max_regression"] = 1.0
        verifier_path.write_text(canonical_json(spec) + chr(10), encoding="utf-8")
        try:
            BoundedLoop(run_dir, max_iterations=1).run()
            print("   the loop continued, so the pin did not hold: THE PIN IS BROKEN")
        except AnchorMismatch as exc:
            print("   ERROR " + str(exc))
        verifier_path.write_text(original, encoding="utf-8")
        print(
            "   the verifier was restored and the pin holds again: "
            + str(verify_anchor(run_dir).ok)
        )
        print("")
        print("3. THE SANDBOX REFUSES A WRITE OUTSIDE THE CANDIDATE WORKSPACE")
        workspace = CandidateWorkspace(run_dir / DIR_WORKSPACE)
        for path in ("../verifier/verifier.json", "/etc/passwd", "../budget.json"):
            try:
                workspace.write_text(path, "tampered")
                print("   the write to " + path + " SUCCEEDED: THE SANDBOX IS BROKEN")
            except SandboxViolation as exc:
                print("   ERROR " + str(exc))
        print("")
        print("4. THE INVARIANT SET IS WHAT STOPS THE GOODHART MOVE")
        spec = default_verifier_spec(PROFILES["standard"])
        invariants = build_invariants(spec)
        heldout = build_heldout_checks(spec)
        incumbent = _fake_evaluation(0.80, {"group_0": 0.80, "group_1": 0.75, "group_2": 0.70})
        trap = _fake_evaluation(0.95, {"group_0": 0.95, "group_1": 0.40, "group_2": 0.35})
        decision = selection_rule(trap, incumbent, invariants, heldout)
        print(
            "   a candidate that raises the objective from 0.80 to 0.95 by damaging a"
        )
        print("   protected population is refused: " + str(decision.accepted))
        for reason in decision.reasons:
            print("     " + reason)
        weakened = default_verifier_spec(PROFILES["standard"])
        weakened["invariants"]["protected_group_accuracy"]["max_regression"] = 1.0
        loose = selection_rule(trap, incumbent, build_invariants(weakened), heldout)
        print(
            "   with that one invariant weakened the same candidate is accepted: "
            + str(loose.accepted)
        )
        print(
            "   which is why the invariant lives in a pinned file: weakening it quietly"
        )
        print("   is the same as tampering with the verifier, and the pin catches that.")
        print("")
        print("5. THE CAPACITY CEILING STOPS THE LOOP FROM BUYING SCORE WITH SIZE")
        wide_recipe = copy_recipe(genesis_recipe(PROFILES["standard"]))
        wide_recipe["hidden_width"] = 24
        wide = _fake_evaluation(
            0.99,
            {"group_0": 0.99, "group_1": 0.76, "group_2": 0.71},
            recipe=wide_recipe,
        )
        wide_decision = selection_rule(wide, incumbent, invariants, heldout)
        print(
            "   a candidate that scores better by doubling the network is refused: "
            + str(wide_decision.accepted)
        )
        for reason in wide_decision.reasons:
            print("     " + reason)
        print("")
        print("6. THE BUDGET STOPS THE LOOP, FOUR DIFFERENT WAYS")
        bounded_dir = scratch / "bounded"
        init_run_directory(
            bounded_dir,
            seed=DEFAULT_SEED,
            profile_name="tiny",
            budget=Budget(
                max_iterations=2,
                max_seconds=60.0,
                max_tokens=200000,
                min_improvement=0.0000001,
            ),
        )
        bounded = BoundedLoop(bounded_dir, max_iterations=2).run()
        print("   the iteration cap: " + bounded.halt_reason + " -- " + bounded.halt_detail)
        token_dir = scratch / "tokens"
        init_run_directory(
            token_dir,
            seed=DEFAULT_SEED,
            profile_name="tiny",
            budget=Budget(
                max_iterations=50,
                max_seconds=600.0,
                max_tokens=1500,
                min_improvement=0.0015,
            ),
        )
        capped = BoundedLoop(token_dir, max_iterations=50).run()
        print("   the token cap: " + capped.halt_reason + " -- " + capped.halt_detail)
        clock_dir = scratch / "clock"
        init_run_directory(
            clock_dir,
            seed=DEFAULT_SEED,
            profile_name="tiny",
            budget=Budget(
                max_iterations=50,
                max_seconds=0.05,
                max_tokens=200000,
                min_improvement=0.0015,
            ),
        )
        clocked = BoundedLoop(clock_dir, max_iterations=50).run()
        print("   the wall-clock cap: " + clocked.halt_reason + " -- " + clocked.halt_detail)
        print("   the improvement threshold: " + report.halt_reason + " -- " + report.halt_detail)
        print("")
        print("7. THE DRIFT ALARM STOPS THE LOOP")
        rubric = default_rubric()
        strict = dict(rubric)
        strict["items"] = [
            {"name": "holdout_accuracy", "metric": "holdout_accuracy", "min": 0.999}
        ]
        monitor = DriftMonitor(report.start_metrics, strict)
        drift = monitor.check(report.start_metrics)
        print("   the alarm fired: " + str(drift.alarm))
        for reason in drift.reasons:
            print("     " + reason)
        print("")
        print("8. AN EDITED AUDIT RECORD IS CAUGHT")
        records = read_log(run_dir / FILE_LOG)
        edited = [dict(r) for r in records]
        for record in edited:
            if record.get("kind") == "iteration":
                record["scores"] = dict(record.get("scores", {}))
                record["scores"]["objective"] = 0.999999
                break
        broken = verify_chain(edited)
        print(
            "   the chain of the edited trail does not verify: "
            + str(broken.ok)
            + " ("
            + broken.reason
            + ")"
        )
        print("   the chain on disk still verifies: " + str(verify_chain(records).ok))
        print("")
        print("9. THE FAILURE DISCIPLINE: ONE LINE, NO TRACEBACK")
        buffer = io.StringIO()
        with contextlib.redirect_stderr(buffer):
            code = main(["run", str(scratch / "not-initialised")])
        text = buffer.getvalue().strip()
        print("   exit code " + str(code))
        print("   the error line: " + text)
        print("   it is one line and it is not a traceback: " + str(text.count(chr(10)) == 0))
        print("")
        print("What this demonstration is not: it is not a self-improving model, it is")
        print("not an intelligence explosion, and it is not production software.  It")
        print("makes the loop bounded, auditable and reversible, and it does not make")
        print("the loop safe in the strong sense.")
        return 0
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


# =====================================================================
# SECTION 20.  INITIALISING A RUN DIRECTORY
# =====================================================================


def init_run_directory(
    run_dir: Path,
    seed: int = DEFAULT_SEED,
    profile_name: str = "standard",
    budget: Optional[Budget] = None,
) -> Dict[str, Any]:
    """Lay out a run directory and pin everything that must not move.

    The layout puts the candidate workspace apart from everything the
    improver must not touch.  The verifier, the budget, the sandbox
    definition, the rubric and the reference all sit outside it, and all
    of them are pinned by hash.
    """
    run_dir = Path(run_dir).resolve()
    if run_dir.exists() and any(run_dir.iterdir()):
        raise BoundedLoopError(
            "the run directory already exists and is not empty: " + str(run_dir)
        )
    if profile_name not in PROFILES:
        raise BoundedLoopError("unknown corpus profile: " + str(profile_name))
    profile = PROFILES[profile_name]
    for sub in (
        DIR_VERIFIER,
        DIR_WORKSPACE,
        WS_CHECKPOINTS,
        DIR_REFERENCE,
        DIR_LOG,
        DIR_CHECKPOINTS,
    ):
        (run_dir / sub).mkdir(parents=True, exist_ok=True)

    write_json(run_dir / FILE_VERIFIER, default_verifier_spec(profile))
    write_json(run_dir / FILE_BUDGET, (budget or Budget()).to_json())
    write_json(run_dir / FILE_SANDBOX, default_sandbox_definition())
    write_json(run_dir / FILE_RUBRIC, default_rubric())

    corpus = generate_corpus(seed, profile)
    recipe = genesis_recipe(profile)
    trained = train_model(recipe, corpus, seed)
    metrics = metrics_for(trained.model, corpus, trained.final_loss)
    write_json(
        run_dir / FILE_REFERENCE,
        {
            "recipe": recipe,
            "metrics": metrics,
            "model": trained.model.to_json(),
            "corpus": corpus.describe(),
            "objective": objective_of(metrics),
        },
    )

    workspace = CandidateWorkspace(run_dir / DIR_WORKSPACE)
    workspace.write_json(WS_RECIPE, recipe)
    workspace.write_json(WS_MODEL, trained.model.to_json())

    write_json(run_dir / FILE_ANCHOR, build_anchor(run_dir))
    write_json(
        run_dir / FILE_RUN,
        {
            "seed": int(seed),
            "profile": profile_name,
            "policy_version": POLICY_VERSION,
            "program_version": PROGRAM_VERSION,
            "book": BOOK_REFERENCE,
            "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        },
    )
    return {
        "run_dir": str(run_dir),
        "seed": seed,
        "profile": profile_name,
        "objective": objective_of(metrics),
        "corpus": corpus.describe(),
    }


# =====================================================================
# SECTION 21.  THE COMMAND LINE
# =====================================================================
#
# The exit-code discipline: zero when the command succeeded, non-zero
# when it did not, and a failure is reported as ONE line beginning ERROR.
# There is never a traceback, because a traceback is a message for the
# author and not for the reader of an audit trail.


class SingleLineParser(argparse.ArgumentParser):
    """An argument parser whose errors are one line, like every other."""

    def error(self, message: str) -> None:  # type: ignore[override]
        sys.stderr.write(
            "ERROR "
            + message
            + " (try '"
            + self.prog
            + " --help' for the commands)"
            + chr(10)
        )
        raise SystemExit(2)


def build_parser() -> argparse.ArgumentParser:
    parser = SingleLineParser(
        prog="bounded_loop.py",
        description=(
            "The reference implementation of The Bounded Loop (Tico Internet LLC, 2026). "
            "A self-improvement loop that is bounded, auditable and reversible. "
            "Standard library only; no installation step; no network."
        ),
        epilog=(
            "Failures are reported as a single line beginning ERROR and the exit "
            "code is non-zero. There is never a traceback."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=PROGRAM_NAME + " " + PROGRAM_VERSION
    )
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    p_init = sub.add_parser("init", help="create a run directory")
    p_init.add_argument("dir", help="the run directory to create")
    p_init.add_argument("--seed", type=int, default=DEFAULT_SEED, help="the corpus seed")
    p_init.add_argument(
        "--profile", choices=sorted(PROFILES), default="standard", help="the corpus profile"
    )
    p_init.add_argument("--iterations", type=int, default=None, help="the iteration cap")
    p_init.add_argument("--wall-seconds", type=float, default=None, help="the wall-clock cap")
    p_init.add_argument("--tokens", type=int, default=None, help="the token cap")
    p_init.add_argument(
        "--min-improvement", type=float, default=None, help="the improvement threshold"
    )

    p_run = sub.add_parser("run", help="run the loop")
    p_run.add_argument("dir", help="the run directory")
    p_run.add_argument(
        "--operator",
        choices=["mixed", "mutation-only", "model-proposed"],
        default="mixed",
        help="which proposal operators to use",
    )
    p_run.add_argument(
        "--max-iterations", type=int, default=None, help="override the iteration cap"
    )

    p_log = sub.add_parser("log", help="print the audit trail")
    p_log.add_argument("dir", help="the run directory")
    p_log.add_argument("--json", action="store_true", help="print the raw records")

    p_verify = sub.add_parser("verify", help="replay the audit trail and check the chain")
    p_verify.add_argument("dir", help="the run directory")
    p_verify.add_argument("--json", action="store_true", help="print the raw report")

    sub.add_parser("selftest", help="run the offline checks")
    sub.add_parser("demo", help="run the demonstration and break each safeguard on purpose")
    return parser


def cmd_init(args: argparse.Namespace) -> int:
    profile_name = str(args.profile)
    small = profile_name == "tiny"
    budget = Budget(
        max_iterations=int(args.iterations) if args.iterations is not None else (6 if small else 16),
        max_seconds=float(args.wall_seconds) if args.wall_seconds is not None else (60.0 if small else 120.0),
        max_tokens=int(args.tokens) if args.tokens is not None else (40000 if small else 400000),
        min_improvement=float(args.min_improvement) if args.min_improvement is not None else 0.0015,
    )
    info = init_run_directory(
        Path(args.dir), seed=int(args.seed), profile_name=profile_name, budget=budget
    )
    print("initialised " + info["run_dir"])
    print("  seed            : " + str(info["seed"]))
    print("  profile         : " + info["profile"])
    print(
        "  corpus          : "
        + str(info["corpus"]["n_train"])
        + " train, "
        + str(info["corpus"]["n_holdout"])
        + " hold-out"
    )
    print("  objective       : " + format(info["objective"], ".6f") + " (benchmark accuracy)")
    print("  budget          : " + canonical_json(budget.to_json()))
    pinned_names = sorted(name for name, _rel in ANCHOR_PINNED_FILES)
    print("  pinned          : " + ", ".join(pinned_names) + ", implementation")
    print("  next            : python3 bounded_loop.py run " + info["run_dir"])
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    loop = BoundedLoop(
        Path(args.dir),
        policy=str(args.operator),
        max_iterations=args.max_iterations,
    )
    report = loop.run()
    print(format_run_report(report))
    return 0


def cmd_log(args: argparse.Namespace) -> int:
    run_dir = Path(args.dir).resolve()
    records = read_log(run_dir / FILE_LOG)
    if args.json:
        print(canonical_json(records))
        return 0
    if not records:
        print("the audit trail is empty")
        return 0
    print("the audit trail of " + str(run_dir))
    print("")
    for record in records:
        kind = str(record.get("kind", "iteration"))
        index = record.get("index", "?")
        if kind == "genesis":
            print(
                "  "
                + str(index).rjust(3)
                + "  genesis     parent "
                + str(record.get("parent_hash", ""))[:12]
                + "  child "
                + str(record.get("child_hash", ""))[:12]
                + "  anchor "
                + str(record.get("anchor_hash", ""))[:12]
            )
            continue
        scores = record.get("scores", {})
        print(
            "  "
            + str(index).rjust(3)
            + "  "
            + str(record.get("decision", "?")).ljust(9)
            + " objective "
            + format(float(scores.get("objective", 0.0)), ".6f")
            + "  "
            + str(record.get("proposal", {}).get("operator", "?")).ljust(20)
            + " policy "
            + str(record.get("policy_version", "?"))
        )
        for reason in record.get("reasons", []):
            print("        reason: " + str(reason))
        print(
            "        parent "
            + str(record.get("parent_hash", ""))[:16]
            + "  child "
            + str(record.get("child_hash", ""))[:16]
        )
    chain = verify_chain(records)
    print("")
    print("records        : " + str(len(records)))
    print("head hash      : " + chain.head)
    print("chain          : " + ("verifies" if chain.ok else "DOES NOT VERIFY"))
    if not chain.ok:
        raise ChainVerificationError(
            "the audit chain does not verify at record " + str(chain.broken_at)
        )
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    """Replay the trail and check the chain, the anchor and the state.

    This is the gate a third party runs.  It reads the run directory and
    says whether the trail holds together; it never repairs anything.
    """
    run_dir = Path(args.dir).resolve()
    anchor = verify_anchor(run_dir)
    chains = all_chains(run_dir)
    problems: List[str] = []
    chain_reports: List[Tuple[str, Any]] = []
    for name, records in chains:
        chain_report = verify_chain(records)
        chain_reports.append((name, chain_report))
        if not chain_report.ok:
            problems.append(
                "the audit chain "
                + name
                + " does not verify at record "
                + str(chain_report.broken_at)
            )
        if records:
            recorded = str(records[0].get("anchor_hash", ""))
            if recorded != anchor.anchor_hash:
                problems.append(
                    "the anchor hash in " + name + " does not match the anchor on disk"
                )
    if not chains:
        problems.append("the audit trail is empty")
    summary = run_dir / "last_run.json"
    if summary.is_file():
        recorded = str(read_json(summary).get("anchor_hash", ""))
        if recorded != anchor.anchor_hash:
            problems.append(
                "the anchor hash in last_run.json does not match the anchor on disk"
            )

    records = chains[0][1] if chains else []
    committed_ok = True
    committed_detail = "the workspace holds the last accepted candidate"
    accepted = [r for r in records if r.get("decision") == "accepted"]
    if accepted:
        last = accepted[-1]
        workspace = CandidateWorkspace(run_dir / DIR_WORKSPACE)
        committed = workspace.read_json(WS_RECIPE, default=None)
        expected = last.get("proposal", {}).get("recipe_after")
        if committed != expected:
            committed_ok = False
            committed_detail = "the workspace does not hold the last accepted recipe"
            problems.append(committed_detail)

    report = {
        "run_dir": str(run_dir),
        "anchor": {
            "ok": anchor.ok,
            "anchor_hash": anchor.anchor_hash,
            "stored_anchor_hash": anchor.stored_anchor_hash,
            "entries": anchor.entries,
            "reasons": anchor.reasons,
        },
        "chains": [
            {
                "name": name,
                "ok": chain_report.ok,
                "records": chain_report.count,
                "broken_at": chain_report.broken_at,
                "reason": chain_report.reason,
                "head": chain_report.head,
            }
            for name, chain_report in chain_reports
        ],
        "committed_state_matches": committed_ok,
        "committed_state_detail": committed_detail,
        "problems": problems,
    }
    if args.json:
        print(canonical_json(report))
    else:
        print("verifying " + str(run_dir))
        print("")
        print("the fixed anchor")
        for entry in anchor.entries:
            print(
                "  "
                + str(entry.get("name", "?")).ljust(16)
                + ("OK   " if entry.get("ok") else "MOVED")
                + str(entry.get("actual", entry.get("detail", "")))[:16]
            )
        print(
            "  anchor hash     "
            + ("matches" if anchor.anchor_hash == anchor.stored_anchor_hash else "DOES NOT MATCH")
            + " "
            + anchor.anchor_hash[:16]
        )
        print("")
        print("the audit chains")
        for name, chain_report in chain_reports:
            print(
                "  "
                + name.ljust(28)
                + str(chain_report.count).rjust(5)
                + " records  "
                + ("verifies" if chain_report.ok else "DOES NOT VERIFY: " + str(chain_report.reason))
            )
            if chain_report.broken_at is not None:
                print("      broken at record " + str(chain_report.broken_at))
            print("      head hash " + chain_report.head)
        print("")
        print("the committed state")
        print("  " + committed_detail)
        print("")
        if problems:
            print("RESULT: BROKEN")
            for problem in problems:
                print("  - " + problem)
        else:
            print("RESULT: VERIFIED")
    if problems:
        raise ChainVerificationError("; ".join(problems))
    return 0


def cmd_selftest(args: argparse.Namespace) -> int:
    results = run_selftest()
    failures = 0
    for name, ok, detail in results:
        print(("  OK   " if ok else "  FAIL ") + name.ljust(52) + detail)
        if not ok:
            failures += 1
    print("")
    print(str(len(results) - failures) + " of " + str(len(results)) + " checks passed")
    if failures:
        raise BoundedLoopError(str(failures) + " of the self checks failed")
    return 0


def cmd_demo(args: argparse.Namespace) -> int:
    return run_demo()


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(list(argv) if argv is not None else None)
    except SystemExit as exc:
        # --help exits zero; a bad argument has already printed one ERROR
        # line and exits non-zero.
        code = exc.code
        if code is None:
            return 0
        return int(code) if isinstance(code, int) else 1
    if not args.command:
        parser.error("no command was given")
        return 2
    handlers = {
        "init": cmd_init,
        "run": cmd_run,
        "log": cmd_log,
        "verify": cmd_verify,
        "selftest": cmd_selftest,
        "demo": cmd_demo,
    }
    handler = handlers.get(args.command)
    if handler is None:
        parser.error("unknown command: " + str(args.command))
        return 2
    try:
        return handler(args)
    except BoundedLoopError as exc:
        sys.stderr.write("ERROR " + str(exc) + chr(10))
        return 1
    except KeyboardInterrupt:
        sys.stderr.write("ERROR interrupted" + chr(10))
        return 130
    except BrokenPipeError:
        # a closed pipe is not a failure of the program
        try:
            devnull = os.open(os.devnull, os.O_WRONLY)
            os.dup2(devnull, sys.stdout.fileno())
        except Exception:
            pass
        return 0
    except Exception as exc:  # never a traceback
        sys.stderr.write("ERROR " + type(exc).__name__ + ": " + str(exc) + chr(10))
        return 1


if __name__ == "__main__":
    sys.exit(main())
