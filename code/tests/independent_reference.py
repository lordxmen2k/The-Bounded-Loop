"""independent_reference.py -- a second implementation, written separately.

Nothing in this file imports bounded_loop.  It is written from the
specification of the model, of the optimiser and of the chain, in a
deliberately different shape -- matrix-first rather than flat, sums
rather than loops, a hand-built canonicaliser rather than a library
call -- so that a mistake in one implementation does not appear in the
other.

The test suite compares the two.  No external library is used here
either, and none is available in this environment, so the agreement that
is reported is agreement between two implementations written by hand
against the same specification.
"""

import hashlib
import json
import math


# ---------------------------------------------------------------------
# the model
# ---------------------------------------------------------------------


def gauss(rng):
    """A standard normal draw, written out from scratch."""
    u = rng.random()
    while u <= 0.0:
        u = rng.random()
    v = rng.random()
    return math.sqrt(-2.0 * math.log(u)) * math.cos(2.0 * math.pi * v)


def sigmoid(z):
    if z >= 0.0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def forward_logit(params, n_features, hidden, x):
    """The forward pass, written matrix-first.

    The parameter vector is laid out as w1 (hidden rows of n_features),
    then b1, then w2, then b2 -- the same layout as the implementation
    under test, but assembled here as nested lists.
    """
    rows = []
    index = 0
    for _ in range(hidden):
        rows.append(list(params[index:index + n_features]))
        index += n_features
    bias1 = list(params[index:index + hidden])
    index += hidden
    weights2 = list(params[index:index + hidden])
    index += hidden
    bias2 = params[index]
    activations = []
    for o in range(hidden):
        total = sum(rows[o][i] * x[i] for i in range(n_features))
        activations.append(math.tanh(total + bias1[o]))
    return sum(weights2[i] * activations[i] for i in range(hidden)) + bias2


def mean_bce_loss(params, n_features, hidden, rows):
    """The mean binary cross-entropy over a list of (x, y) pairs."""
    if not rows:
        return 0.0
    total = 0.0
    for x, y in rows:
        z = forward_logit(params, n_features, hidden, x)
        total += max(z, 0.0) - z * y + math.log1p(math.exp(-abs(z)))
    return total / float(len(rows))


def finite_difference_gradient(params, n_features, hidden, rows, eps=1e-5):
    """The gradient by central differences.

    This is a different method from backpropagation, not a second copy of
    it, which is what makes the comparison worth making.
    """
    gradient = []
    for i in range(len(params)):
        plus = list(params)
        minus = list(params)
        plus[i] += eps
        minus[i] -= eps
        up = mean_bce_loss(plus, n_features, hidden, rows)
        down = mean_bce_loss(minus, n_features, hidden, rows)
        gradient.append((up - down) / (2.0 * eps))
    return gradient


# ---------------------------------------------------------------------
# the optimiser
# ---------------------------------------------------------------------


def manual_sgd_step(params, grads, learning_rate, momentum, weight_decay, velocity=None):
    """One SGD-with-momentum step, written out longhand.

        g <- gradient + weight_decay * parameter
        v <- momentum * v + g
        p <- p - learning_rate * v
    """
    v = list(velocity) if velocity is not None else [0.0] * len(params)
    updated = []
    for i in range(len(params)):
        g = grads[i] + weight_decay * params[i]
        v[i] = momentum * v[i] + g
        updated.append(params[i] - learning_rate * v[i])
    return updated, v


# ---------------------------------------------------------------------
# the chain
# ---------------------------------------------------------------------


def canonical_json(value):
    """The canonical serialisation, built by hand.

    Sorted keys, no spaces, no NaN.  Built here rather than taken from a
    library call so that a mistake in the canonicalisation cannot be
    masked by using the same function on both sides of the comparison.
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
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(canonical_json(item) for item in value) + "]"
    if isinstance(value, dict):
        parts = []
        for key in sorted(value.keys()):
            parts.append(
                json.dumps(str(key), ensure_ascii=True) + ":" + canonical_json(value[key])
            )
        return "{" + ",".join(parts) + "}"
    raise ValueError("a value of type " + type(value).__name__ + " cannot be canonicalised")


def chain_hash(record, parent_hash):
    """The chain arithmetic, written with incremental hashing."""
    payload = {}
    for key in record:
        if key != "child_hash":
            payload[key] = record[key]
    digest = hashlib.sha256()
    digest.update(parent_hash.encode("utf-8"))
    digest.update(b"|")
    digest.update(canonical_json(payload).encode("utf-8"))
    return digest.hexdigest()


def sha256_file(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()
