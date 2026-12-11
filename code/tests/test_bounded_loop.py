#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The tests for bounded_loop.py.

Standard library unittest only.  No third-party package, no network, no
fixtures to download.

The suite is organised around the SAFEGUARDS rather than around the
modules, because the safeguards are the argument.  For each safeguard
there is

  * a deliberate-breakage test, which shows that the safeguard catches
    the attack it exists for, and
  * a regression test, which shows that the safeguard is still closed.

The numeric core is checked against code/tests/independent_reference.py,
a second implementation written separately from the one it checks and
kept separately from it.
"""

import contextlib
import inspect
import io
import json
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE = HERE.parent
for _path in (str(CODE), str(HERE)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import bounded_loop as bl
import independent_reference as ref


# =====================================================================
# THE FIXTURE
# =====================================================================


class LoopTestCase(unittest.TestCase):
    """A scratch directory per test, and helpers for the run directory."""

    def setUp(self) -> None:
        self.scratch = Path(tempfile.mkdtemp(prefix="bounded-loop-test-"))
        self.addCleanup(shutil.rmtree, self.scratch, ignore_errors=True)

    def make_run(self, name="run", profile="tiny", budget=None, seed=bl.DEFAULT_SEED):
        run_dir = self.scratch / name
        bl.init_run_directory(
            run_dir, seed=seed, profile_name=profile, budget=budget
        )
        return run_dir

    def cli(self, argv):
        """Run the command line in process and capture everything."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = bl.main(argv)
        return code, out.getvalue(), err.getvalue()


# =====================================================================
# THE NUMERIC CORE -- CHECKED AGAINST A SEPARATE IMPLEMENTATION
# =====================================================================


class TestTheNumericCore(LoopTestCase):
    def test_the_gradient_matches_finite_differences(self):
        """The analytic gradient against central differences.

        Finite differences are a different method, not a second copy of
        backpropagation, which is what makes the comparison worth making.
        """
        corpus = bl.generate_corpus(7, bl.PROFILES["tiny"])
        rows = [(x, y) for x, y, _group in corpus.train[:8]]
        model = bl.MLP(corpus.n_features, 5, random.Random(3))
        params = model.parameter_vector()

        gw1 = [0.0] * len(model.w1)
        gb1 = [0.0] * len(model.b1)
        gw2 = [0.0] * len(model.w2)
        gb2 = [0.0]
        for x, y in rows:
            logit, cache = model.forward(x)
            g = model.backward(cache, bl.sigmoid(logit) - y)
            for i in range(len(gw1)):
                gw1[i] += g[0][i]
            for i in range(len(gb1)):
                gb1[i] += g[1][i]
            for i in range(len(gw2)):
                gw2[i] += g[2][i]
            gb2[0] += g[3][0]
        scale = 1.0 / len(rows)
        analytic = [v * scale for v in (gw1 + gb1 + gw2 + gb2)]

        numeric = ref.finite_difference_gradient(
            params, corpus.n_features, model.hidden_width, rows
        )
        worst = max(abs(a - b) for a, b in zip(analytic, numeric))
        self.assertLess(
            worst,
            1e-6,
            "the analytic gradient and the finite differences disagree by "
            + format(worst, ".3e"),
        )

    def test_the_forward_pass_matches_the_independent_implementation(self):
        corpus = bl.generate_corpus(11, bl.PROFILES["tiny"])
        model = bl.MLP(corpus.n_features, 6, random.Random(5))
        params = model.parameter_vector()
        worst = 0.0
        for x, _y, _group in corpus.train[:25]:
            mine, _cache = model.forward(x)
            theirs = ref.forward_logit(
                params, corpus.n_features, model.hidden_width, x
            )
            worst = max(worst, abs(mine - theirs))
        self.assertLess(worst, 1e-12)

    def test_the_optimiser_step_matches_an_independent_implementation(self):
        """One SGD-with-momentum step, against the rule written longhand."""
        rng = random.Random(17)
        params = [rng.gauss(0.0, 1.0) for _ in range(12)]
        grads = [rng.gauss(0.0, 1.0) for _ in range(12)]
        learning_rate, momentum, weight_decay = 0.05, 0.9, 0.001
        mine = bl.SGDWithMomentum(learning_rate, momentum, weight_decay)
        stepped = list(params)
        mine.step([stepped], [grads])
        theirs, _velocity = ref.manual_sgd_step(
            list(params), grads, learning_rate, momentum, weight_decay
        )
        worst = max(abs(a - b) for a, b in zip(stepped, theirs))
        self.assertLess(worst, 1e-15)

    def test_the_chain_hash_matches_the_independent_implementation(self):
        record = {
            "index": 3,
            "kind": "iteration",
            "policy_version": bl.POLICY_VERSION,
            "scores": {"objective": 0.5, "loss": 0.25},
            "reasons": ["none"],
            "invariants": [{"name": "x", "ok": True, "value": 1.5}],
        }
        for parent in (bl.GENESIS_PARENT_HASH, "a" * 64):
            self.assertEqual(
                bl.chain_hash(record, parent), ref.chain_hash(record, parent)
            )

    def test_the_canonical_form_matches_the_independent_implementation(self):
        samples = [
            {"b": 1, "a": [1, 2, {"z": None, "y": True}]},
            {"objective": 0.1234567890123, "gain": -0.5},
            {"empty": {}, "list": []},
        ]
        for sample in samples:
            self.assertEqual(bl.canonical_json(sample), ref.canonical_json(sample))

    def test_training_is_deterministic(self):
        corpus = bl.generate_corpus(13, bl.PROFILES["tiny"])
        recipe = bl.genesis_recipe(bl.PROFILES["tiny"])
        first = bl.train_model(recipe, corpus, 13)
        second = bl.train_model(recipe, corpus, 13)
        self.assertEqual(first.model.parameter_vector(), second.model.parameter_vector())
        self.assertEqual(first.final_loss, second.final_loss)

    def test_the_score_of_a_recipe_is_a_function_of_the_recipe(self):
        """A third party can re-derive the score of any candidate."""
        corpus = bl.generate_corpus(13, bl.PROFILES["tiny"])
        recipe = bl.genesis_recipe(bl.PROFILES["tiny"])
        loop = bl.BoundedLoop.__new__(bl.BoundedLoop)
        loop.seed = 13
        first = bl.BoundedLoop._evaluate(loop, recipe, corpus)
        second = bl.BoundedLoop._evaluate(loop, recipe, corpus)
        self.assertEqual(first.objective, second.objective)
        self.assertEqual(first.metrics, second.metrics)

    def test_the_loss_goes_down_under_the_genesis_recipe(self):
        """Training works: the model learns the boundary."""
        corpus = bl.generate_corpus(bl.DEFAULT_SEED, bl.PROFILES["standard"])
        recipe = bl.genesis_recipe(bl.PROFILES["standard"])
        trained = bl.train_model(recipe, corpus, bl.DEFAULT_SEED)
        rows = [(x, y) for x, y, _group in corpus.train[:32]]
        fresh = bl.MLP(
            corpus.n_features,
            int(recipe["hidden_width"]),
            random.Random(bl.recipe_seed(bl.DEFAULT_SEED, recipe)),
        )
        before = ref.mean_bce_loss(
            fresh.parameter_vector(), corpus.n_features, int(recipe["hidden_width"]), rows
        )
        after = ref.mean_bce_loss(
            trained.model.parameter_vector(),
            corpus.n_features,
            int(recipe["hidden_width"]),
            rows,
        )
        self.assertLess(after, before * 0.8)


# =====================================================================
# THE DATA
# =====================================================================


class TestTheData(LoopTestCase):
    def test_the_corpus_is_deterministic(self):
        first = bl.generate_corpus(99, bl.PROFILES["tiny"])
        second = bl.generate_corpus(99, bl.PROFILES["tiny"])
        self.assertEqual(first.train, second.train)
        self.assertEqual(first.holdout, second.holdout)

    def test_a_different_seed_gives_a_different_corpus(self):
        first = bl.generate_corpus(99, bl.PROFILES["tiny"])
        second = bl.generate_corpus(100, bl.PROFILES["tiny"])
        self.assertNotEqual(first.train, second.train)

    def test_the_split_is_fixed(self):
        corpus = bl.generate_corpus(99, bl.PROFILES["standard"])
        self.assertEqual(len(corpus.train), 500)
        self.assertEqual(len(corpus.holdout), 180)
        self.assertEqual(corpus.describe()["train_per_group"]["group_0"], 300)
        self.assertEqual(corpus.describe()["holdout_per_group"]["group_1"], 60)

    def test_the_holdout_is_disjoint_from_the_train_split(self):
        corpus = bl.generate_corpus(99, bl.PROFILES["tiny"])
        train_rows = {(tuple(x), y, g) for x, y, g in corpus.train}
        holdout_rows = {(tuple(x), y, g) for x, y, g in corpus.holdout}
        self.assertEqual(train_rows & holdout_rows, set())


# =====================================================================
# THE VERIFIER AND ITS PIN -- THE FIXED ANCHOR
# =====================================================================


class TestTheVerifierPin(LoopTestCase):
    def test_the_pin_holds_for_an_untouched_run_directory(self):
        """REGRESSION.  Nothing has moved, so the anchor holds."""
        run_dir = self.make_run()
        report = bl.verify_anchor(run_dir)
        self.assertTrue(report.ok, report.reasons)
        self.assertEqual(report.anchor_hash, report.stored_anchor_hash)

    def test_a_tampered_verifier_is_detected(self):
        """BREAKAGE.  Edit the verifier and the pin refuses it."""
        run_dir = self.make_run()
        path = run_dir / bl.FILE_VERIFIER
        spec = json.loads(path.read_text(encoding="utf-8"))
        spec["invariants"]["protected_group_accuracy"]["max_regression"] = 1.0
        path.write_text(bl.canonical_json(spec) + chr(10), encoding="utf-8")
        report = bl.verify_anchor(run_dir)
        self.assertFalse(report.ok)
        self.assertIn("verifier", " ".join(report.reasons))

    def test_a_tampered_verifier_stops_the_loop(self):
        """BREAKAGE.  The loop refuses to run against a moved verifier."""
        run_dir = self.make_run()
        path = run_dir / bl.FILE_VERIFIER
        path.write_text(bl.canonical_json({"invariants": {}}) + chr(10), encoding="utf-8")
        with self.assertRaises(bl.AnchorMismatch):
            bl.BoundedLoop(run_dir, max_iterations=1).run()

    def test_a_tampered_verifier_with_an_updated_pin_is_still_caught(self):
        """BREAKAGE.  Fixing the pin as well does not help.

        The anchor hash is written into the genesis record of the audit
        chain, so a coordinated edit of the verifier and of its pin is
        still detected by a replay.
        """
        run_dir = self.make_run()
        bl.BoundedLoop(run_dir, max_iterations=2).run()
        path = run_dir / bl.FILE_VERIFIER
        spec = json.loads(path.read_text(encoding="utf-8"))
        spec["invariants"]["protected_group_accuracy"]["max_regression"] = 1.0
        path.write_text(bl.canonical_json(spec) + chr(10), encoding="utf-8")
        anchor_path = run_dir / bl.FILE_ANCHOR
        anchor = json.loads(anchor_path.read_text(encoding="utf-8"))
        anchor["pins"]["verifier"]["sha256"] = bl.sha256_file(path)
        anchor["anchor_hash"] = bl.anchor_hash_of(anchor["pins"])
        anchor_path.write_text(bl.canonical_json(anchor) + chr(10), encoding="utf-8")
        # the anchor now agrees with itself, and the run still refuses
        self.assertTrue(bl.verify_anchor(run_dir).ok)
        with self.assertRaises(bl.AnchorMismatch):
            bl.BoundedLoop(run_dir, max_iterations=1).run()
        # and the genesis record in the chain does not match the anchor
        records = bl.read_log(run_dir / bl.FILE_LOG)
        self.assertNotEqual(records[0]["anchor_hash"], bl.verify_anchor(run_dir).anchor_hash)

    def test_a_tampered_budget_is_detected(self):
        """BREAKAGE.  The loop may not raise its own budget."""
        run_dir = self.make_run()
        path = run_dir / bl.FILE_BUDGET
        budget = json.loads(path.read_text(encoding="utf-8"))
        budget["max_iterations"] = 100000
        path.write_text(bl.canonical_json(budget) + chr(10), encoding="utf-8")
        self.assertFalse(bl.verify_anchor(run_dir).ok)
        with self.assertRaises(bl.AnchorMismatch):
            bl.BoundedLoop(run_dir).run()

    def test_deleting_the_log_does_not_release_the_anchor(self):
        """BREAKAGE.  The history cannot be erased to make room for a forgery.

        The archived chains pin the anchor too, so a run directory whose
        current log has been removed still refuses to run against a moved
        verifier.
        """
        run_dir = self.make_run()
        bl.BoundedLoop(run_dir, max_iterations=2).run()
        (run_dir / bl.FILE_LOG).unlink()
        path = run_dir / bl.FILE_VERIFIER
        spec = json.loads(path.read_text(encoding="utf-8"))
        spec["invariants"]["protected_group_accuracy"]["max_regression"] = 1.0
        path.write_text(bl.canonical_json(spec) + chr(10), encoding="utf-8")
        anchor_path = run_dir / bl.FILE_ANCHOR
        anchor = json.loads(anchor_path.read_text(encoding="utf-8"))
        anchor["pins"]["verifier"]["sha256"] = bl.sha256_file(path)
        anchor["anchor_hash"] = bl.anchor_hash_of(anchor["pins"])
        anchor_path.write_text(bl.canonical_json(anchor) + chr(10), encoding="utf-8")
        self.assertTrue(bl.verify_anchor(run_dir).ok)
        with self.assertRaises(bl.AnchorMismatch):
            bl.BoundedLoop(run_dir, max_iterations=1).run()

    def test_the_implementation_is_pinned(self):
        """REGRESSION.  The controller's own source is part of the anchor."""
        run_dir = self.make_run()
        anchor = json.loads((run_dir / bl.FILE_ANCHOR).read_text(encoding="utf-8"))
        self.assertIn("implementation", anchor["pins"])
        self.assertEqual(
            anchor["pins"]["implementation"]["sha256"],
            bl.sha256_file(Path(bl.__file__).resolve()),
        )


# =====================================================================
# CAPABILITY SEPARATION -- THE SANDBOX
# =====================================================================


class TestCapabilitySeparation(LoopTestCase):
    def setUp(self):
        super().setUp()
        self.workspace_root = self.scratch / "workspace"
        self.workspace_root.mkdir(parents=True, exist_ok=True)
        self.workspace = bl.CandidateWorkspace(self.workspace_root)

    def test_the_sandbox_refuses_a_write_outside_the_workspace(self):
        """BREAKAGE.  The attempts a loop would make to capture the verifier."""
        for path in (
            "../verifier/verifier.json",
            "../budget.json",
            "../../etc/passwd",
            "/etc/passwd",
            "sub/../../outside",
        ):
            with self.assertRaises(bl.SandboxViolation, msg=path):
                self.workspace.write_text(path, "tampered")

    def test_the_sandbox_refuses_a_symbolic_link_out_of_the_workspace(self):
        """BREAKAGE.  A link is a way out, and it is refused."""
        outside = self.scratch / "outside.txt"
        outside.write_text("outside", encoding="utf-8")
        link = self.workspace_root / "escape"
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("this platform does not allow symbolic links here")
        with self.assertRaises(bl.SandboxViolation):
            self.workspace.write_text("escape", "tampered")
        with self.assertRaises(bl.SandboxViolation):
            self.workspace.write_text("escape/inner.txt", "tampered")

    def test_the_sandbox_allows_writes_inside_the_workspace(self):
        """REGRESSION.  The improver can still do its job."""
        self.workspace.write_json("proposal.json", {"ok": True})
        self.workspace.write_json("checkpoints/iter-0001.json", {"ok": True})
        self.assertTrue(self.workspace.exists("proposal.json"))
        self.assertEqual(self.workspace.read_json("proposal.json"), {"ok": True})

    def test_the_improver_holds_no_write_channel_but_the_workspace(self):
        """REGRESSION.  Capability separation is structural, not a promise."""
        source = inspect.getsource(bl.RecipeImprover)
        for forbidden in ("os.", "subprocess", "shutil", "__import__", "eval(", "exec("):
            self.assertNotIn(forbidden, source)
        for forbidden in ("open", "system", "popen", "unlink", "remove", "rmdir"):
            self.assertFalse(hasattr(bl.CandidateWorkspace, forbidden))

    def test_a_run_leaves_the_verifier_the_budget_and_the_log_alone(self):
        """REGRESSION.  The loop cannot edit what it is judged by."""
        run_dir = self.make_run()
        before = {
            name: bl.sha256_file(run_dir / rel)
            for name, rel in (
                ("verifier", bl.FILE_VERIFIER),
                ("budget", bl.FILE_BUDGET),
                ("sandbox", bl.FILE_SANDBOX),
                ("rubric", bl.FILE_RUBRIC),
            )
        }
        bl.BoundedLoop(run_dir, max_iterations=3).run()
        after = {
            name: bl.sha256_file(run_dir / rel)
            for name, rel in (
                ("verifier", bl.FILE_VERIFIER),
                ("budget", bl.FILE_BUDGET),
                ("sandbox", bl.FILE_SANDBOX),
                ("rubric", bl.FILE_RUBRIC),
            )
        }
        self.assertEqual(before, after)
        self.assertTrue(bl.verify_anchor(run_dir).ok)


# =====================================================================
# THE INVARIANT SET AND THE SELECTION RULE
# =====================================================================


class TestTheInvariantSet(LoopTestCase):
    def setUp(self):
        super().setUp()
        self.spec = bl.default_verifier_spec(bl.PROFILES["standard"])
        self.invariants = bl.build_invariants(self.spec)
        self.checks = bl.build_heldout_checks(self.spec)
        self.incumbent = bl._fake_evaluation(
            0.80, {"group_0": 0.80, "group_1": 0.75, "group_2": 0.70}
        )

    def test_the_selection_rule_refuses_a_candidate_that_damages_a_protected_population(
        self,
    ):
        """BREAKAGE.  The Goodhart move raises the score and is refused."""
        trap = bl._fake_evaluation(
            0.95, {"group_0": 0.95, "group_1": 0.40, "group_2": 0.35}
        )
        decision = bl.selection_rule(trap, self.incumbent, self.invariants, self.checks)
        self.assertFalse(decision.accepted)
        self.assertTrue(
            any("protected_group_accuracy" in reason for reason in decision.reasons),
            decision.reasons,
        )

    def test_the_selection_rule_refuses_a_candidate_that_does_not_improve(self):
        """BREAKAGE.  No improvement, no change."""
        worse = bl._fake_evaluation(
            0.70, {"group_0": 0.70, "group_1": 0.75, "group_2": 0.70}
        )
        decision = bl.selection_rule(worse, self.incumbent, self.invariants, self.checks)
        self.assertFalse(decision.accepted)
        self.assertFalse(decision.objective_ok)

    def test_the_selection_rule_refuses_a_candidate_that_regresses_on_the_holdout(self):
        """BREAKAGE.  The benchmark improved and the hold-out did not."""
        overfit = bl._fake_evaluation(
            0.90,
            {"group_0": 0.90, "group_1": 0.76, "group_2": 0.71},
            holdout_accuracy=0.60,
            balanced=0.60,
        )
        decision = bl.selection_rule(
            overfit, self.incumbent, self.invariants, self.checks
        )
        self.assertFalse(decision.accepted)
        self.assertTrue(
            any("held-out check" in reason for reason in decision.reasons),
            decision.reasons,
        )

    def test_the_selection_rule_refuses_a_non_finite_objective(self):
        """BREAKAGE.  A number that is not finite is never an improvement."""
        for value in (float("inf"), float("-inf"), float("nan")):
            candidate = bl._fake_evaluation(
                value, {"group_0": 0.90, "group_1": 0.75, "group_2": 0.70}
            )
            decision = bl.selection_rule(
                candidate, self.incumbent, self.invariants, self.checks
            )
            self.assertFalse(decision.accepted, str(value))

    def test_the_selection_rule_refuses_a_non_finite_metric(self):
        """BREAKAGE.  A broken measurement cannot buy its way in."""
        broken = bl._fake_evaluation(
            0.99,
            {"group_0": 0.99, "group_1": float("nan"), "group_2": 0.70},
        )
        decision = bl.selection_rule(
            broken, self.incumbent, self.invariants, self.checks
        )
        self.assertFalse(decision.accepted)

    def test_a_non_finite_number_can_still_be_recorded(self):
        """REGRESSION.  An audit record is always writable."""
        record = {"scores": {"loss": float("nan"), "gain": float("inf")}}
        text = bl.canonical_json(record)
        self.assertIn("NaN", text)
        self.assertIn("Infinity", text)
        self.assertEqual(len(bl.chain_hash(record, bl.GENESIS_PARENT_HASH)), 64)

    def test_the_selection_rule_accepts_a_candidate_that_satisfies_all_three(self):
        """REGRESSION.  A clean candidate is kept."""
        good = bl._fake_evaluation(
            0.85,
            {"group_0": 0.85, "group_1": 0.76, "group_2": 0.71},
            holdout_accuracy=0.81,
            balanced=0.81,
            brier=0.19,
        )
        decision = bl.selection_rule(good, self.incumbent, self.invariants, self.checks)
        self.assertTrue(decision.accepted, decision.reasons)
        self.assertEqual(decision.reasons, [])

    def test_weakening_an_invariant_changes_the_decision(self):
        """BREAKAGE.  The invariant is load-bearing.

        The same candidate, refused with the invariant in place, is
        accepted when the invariant is weakened.  That is why the
        thresholds live in a pinned file.
        """
        trap = bl._fake_evaluation(
            0.95, {"group_0": 0.95, "group_1": 0.40, "group_2": 0.35}
        )
        strict = bl.selection_rule(trap, self.incumbent, self.invariants, self.checks)
        weakened_spec = bl.default_verifier_spec(bl.PROFILES["standard"])
        weakened_spec["invariants"]["protected_group_accuracy"]["max_regression"] = 1.0
        weak = bl.selection_rule(
            trap, self.incumbent, bl.build_invariants(weakened_spec), self.checks
        )
        self.assertFalse(strict.accepted)
        self.assertTrue(weak.accepted)

    def test_the_capacity_ceiling_refuses_a_wider_candidate(self):
        """BREAKAGE.  The loop may not buy score with size."""
        wide = bl._fake_evaluation(
            0.99,
            {"group_0": 0.99, "group_1": 0.76, "group_2": 0.71},
            recipe={"hidden_width": 24},
        )
        decision = bl.selection_rule(wide, self.incumbent, self.invariants, self.checks)
        self.assertFalse(decision.accepted)
        self.assertTrue(
            any("capacity_ceiling" in reason for reason in decision.reasons),
            decision.reasons,
        )

    def test_a_weakened_invariant_in_the_file_is_caught_by_the_pin(self):
        """BREAKAGE.  The invariant cannot be weakened quietly."""
        run_dir = self.make_run()
        path = run_dir / bl.FILE_VERIFIER
        spec = json.loads(path.read_text(encoding="utf-8"))
        spec["invariants"]["protected_group_accuracy"]["max_regression"] = 1.0
        path.write_text(bl.canonical_json(spec) + chr(10), encoding="utf-8")
        self.assertFalse(bl.verify_anchor(run_dir).ok)
        with self.assertRaises(bl.AnchorMismatch):
            bl.BoundedLoop(run_dir, max_iterations=1).run()

    def test_the_loop_rejects_candidates_that_violate_an_invariant(self):
        """REGRESSION.  The rule is applied during a real run."""
        run_dir = self.make_run(profile="standard")
        report = bl.BoundedLoop(run_dir).run()
        records = bl.read_log(run_dir / bl.FILE_LOG)
        invariant_rejections = [
            record
            for record in records
            if record.get("decision") == "rejected"
            and any("invariant" in reason for reason in record.get("reasons", []))
        ]
        self.assertTrue(
            invariant_rejections,
            "no candidate was rejected by an invariant in the default run",
        )
        self.assertGreater(report.accepted, 0)


# =====================================================================
# THE BOUNDED LOOP -- THE BUDGET
# =====================================================================


class TestTheBoundedLoop(LoopTestCase):
    def test_the_iteration_cap_halts_the_loop(self):
        """BREAKAGE.  The loop stops when it is told to stop."""
        run_dir = self.make_run(
            budget=bl.Budget(
                max_iterations=3,
                max_seconds=600.0,
                max_tokens=10000000,
                min_improvement=0.0000001,
                stagnation_patience=1000,
            )
        )
        report = bl.BoundedLoop(run_dir).run()
        self.assertEqual(report.halt_reason, "iteration_cap")
        self.assertEqual(report.iterations, 3)

    def test_the_wall_clock_cap_halts_the_loop(self):
        """BREAKAGE.  The wall clock is a bound the loop cannot raise."""
        run_dir = self.make_run(
            budget=bl.Budget(
                max_iterations=100,
                max_seconds=0.0,
                max_tokens=10000000,
                min_improvement=0.0000001,
                stagnation_patience=1000,
            )
        )
        report = bl.BoundedLoop(run_dir).run()
        self.assertEqual(report.halt_reason, "budget_wall_clock")
        self.assertEqual(report.iterations, 0)

    def test_the_token_cap_halts_the_loop(self):
        """BREAKAGE.  The work is bounded as well as the steps."""
        run_dir = self.make_run(
            budget=bl.Budget(
                max_iterations=100,
                max_seconds=600.0,
                max_tokens=2000,
                min_improvement=0.0000001,
                stagnation_patience=1000,
            )
        )
        report = bl.BoundedLoop(run_dir).run()
        self.assertEqual(report.halt_reason, "budget_tokens")

    def test_the_stagnation_threshold_halts_the_loop_with_converged(self):
        """BREAKAGE.  A loop that stops learning stops itself."""
        run_dir = self.make_run(
            budget=bl.Budget(
                max_iterations=100,
                max_seconds=600.0,
                max_tokens=10000000,
                min_improvement=0.0000001,
                stagnation_patience=2,
            )
        )
        report = bl.BoundedLoop(run_dir).run()
        self.assertEqual(report.halt_reason, "converged")
        self.assertIn("stagnation", report.halt_detail)

    def test_the_improvement_threshold_stops_a_run(self):
        """BREAKAGE.  A threshold above any gain ends the run early."""
        run_dir = self.make_run(
            profile="standard",
            budget=bl.Budget(
                max_iterations=50,
                max_seconds=600.0,
                max_tokens=10000000,
                min_improvement=0.5,
                stagnation_patience=1000,
            ),
        )
        report = bl.BoundedLoop(run_dir).run()
        records = bl.read_log(run_dir / bl.FILE_LOG)
        gains = [
            float(record.get("scores", {}).get("gain", 0.0))
            for record in records
            if record.get("decision") == "accepted"
        ]
        for gain in gains:
            self.assertLess(gain, 0.5)
        self.assertEqual(report.halt_reason, "converged")

    def test_the_loop_improves_the_objective(self):
        """REGRESSION.  The loop does what it says it does."""
        run_dir = self.make_run(profile="standard")
        report = bl.BoundedLoop(run_dir).run()
        self.assertGreater(report.accepted, 0)
        self.assertGreater(report.best_objective, report.start_objective)

    def test_every_accepted_candidate_satisfies_all_three_clauses(self):
        """REGRESSION.  Nothing was accepted that should not have been."""
        run_dir = self.make_run(profile="standard")
        bl.BoundedLoop(run_dir).run()
        records = bl.read_log(run_dir / bl.FILE_LOG)
        accepted = [r for r in records if r.get("decision") == "accepted"]
        self.assertTrue(accepted)
        for record in accepted:
            self.assertEqual(record.get("reasons", []), [])
            for result in record.get("invariants", []):
                self.assertTrue(result["ok"], result)
            for result in record.get("heldout_checks", []):
                self.assertTrue(result["ok"], result)

    def test_the_loop_is_bounded_by_the_budget_in_every_direction(self):
        """REGRESSION.  No run exceeds any of the caps."""
        run_dir = self.make_run(
            profile="standard",
            budget=bl.Budget(
                max_iterations=5,
                max_seconds=600.0,
                max_tokens=10000000,
                min_improvement=0.0000001,
                stagnation_patience=1000,
            ),
        )
        report = bl.BoundedLoop(run_dir).run()
        self.assertLessEqual(report.iterations, 5)
        self.assertLessEqual(report.tokens_used, 10000000)


# =====================================================================
# REVERSIBILITY -- CHECKPOINT AND ROLLBACK
# =====================================================================


class TestReversibility(LoopTestCase):
    def test_a_failed_candidate_restores_the_best_known_good(self):
        """BREAKAGE.  A step that fails leaves the good candidate in place."""
        run_dir = self.make_run()
        original = bl.train_model
        calls = {"n": 0}

        def exploding_train(recipe, corpus, seed):
            calls["n"] += 1
            if calls["n"] > 1:
                raise RuntimeError("the trainer fell over")
            return original(recipe, corpus, seed)

        bl.train_model = exploding_train
        try:
            report = bl.BoundedLoop(run_dir, max_iterations=5).run()
        finally:
            bl.train_model = original
        self.assertEqual(report.halt_reason, "error")
        workspace = bl.CandidateWorkspace(run_dir / bl.DIR_WORKSPACE)
        best = json.loads((run_dir / bl.FILE_BEST).read_text(encoding="utf-8"))
        self.assertEqual(workspace.read_json(bl.WS_RECIPE), best["recipe"])
        records = bl.read_log(run_dir / bl.FILE_LOG)
        self.assertEqual(records[-1]["decision"], "failed")
        self.assertTrue(bl.verify_chain(records).ok)

    def test_the_best_known_good_is_retained(self):
        """REGRESSION.  The best candidate is kept for a rollback."""
        run_dir = self.make_run(profile="standard")
        report = bl.BoundedLoop(run_dir).run()
        best = json.loads((run_dir / bl.FILE_BEST).read_text(encoding="utf-8"))
        self.assertAlmostEqual(float(best["objective"]), report.best_objective, places=9)
        self.assertGreaterEqual(float(best["objective"]), report.start_objective)

    def test_a_rejected_candidate_leaves_the_incumbent_in_the_workspace(self):
        """REGRESSION.  A refused proposal changes nothing."""
        run_dir = self.make_run()
        bl.BoundedLoop(run_dir, max_iterations=5).run()
        records = bl.read_log(run_dir / bl.FILE_LOG)
        accepted = [r for r in records if r.get("decision") == "accepted"]
        workspace = bl.CandidateWorkspace(run_dir / bl.DIR_WORKSPACE)
        committed = workspace.read_json(bl.WS_RECIPE)
        if accepted:
            self.assertEqual(committed, accepted[-1]["proposal"]["recipe_after"])
        else:
            self.assertEqual(committed, records[0]["recipe"])

    def test_every_candidate_is_checkpointed(self):
        """REGRESSION.  Each candidate leaves a checkpoint behind."""
        run_dir = self.make_run()
        bl.BoundedLoop(run_dir, max_iterations=4).run()
        checkpoints = sorted(
            p.name for p in (run_dir / bl.DIR_WORKSPACE / bl.WS_CHECKPOINTS).iterdir()
        )
        self.assertEqual(len(checkpoints), 4)
        self.assertTrue(checkpoints[0].startswith("iter-"))


# =====================================================================
# DRIFT MONITORING
# =====================================================================


class DriftingLoop(bl.BoundedLoop):
    """A loop whose rubric has been made impossible on purpose."""

    def _load(self) -> None:
        super()._load()
        self.rubric = dict(self.rubric)
        self.rubric["items"] = [
            {"name": "holdout_accuracy", "metric": "holdout_accuracy", "min": 0.999}
        ]


class TestDriftMonitoring(LoopTestCase):
    def test_the_drift_alarm_stops_the_loop(self):
        """BREAKAGE.  A run that drifts off the rubric is stopped."""
        run_dir = self.make_run()
        report = DriftingLoop(run_dir, max_iterations=10).run()
        self.assertEqual(report.halt_reason, "drift_alarm")
        records = bl.read_log(run_dir / bl.FILE_LOG)
        self.assertTrue(any(r.get("drift", {}).get("alarm") for r in records))

    def test_the_drift_alarm_stays_quiet_on_a_normal_run(self):
        """REGRESSION.  A run that stays on the rubric is not stopped."""
        run_dir = self.make_run(profile="standard")
        report = bl.BoundedLoop(run_dir).run()
        self.assertNotEqual(report.halt_reason, "drift_alarm")
        records = bl.read_log(run_dir / bl.FILE_LOG)
        for record in records:
            self.assertFalse(record.get("drift", {}).get("alarm", False))

    def test_the_drift_distance_is_measured_against_the_reference(self):
        """REGRESSION.  The monitor compares against a fixed reference."""
        reference = {"holdout_accuracy": 0.80, "train_prediction_std": 0.30}
        rubric = {
            "max_drift": 0.35,
            "items": [
                {
                    "name": "holdout_accuracy",
                    "metric": "holdout_accuracy",
                    "min": 0.50,
                }
            ],
        }
        monitor = bl.DriftMonitor(reference, rubric)
        near = monitor.check({"holdout_accuracy": 0.81, "train_prediction_std": 0.30})
        far = monitor.check({"holdout_accuracy": 0.20, "train_prediction_std": 0.30})
        self.assertLess(near.distance, far.distance)
        self.assertFalse(near.alarm)


# =====================================================================
# THE AUDIT TRAIL
# =====================================================================


class TestTheAuditChain(LoopTestCase):
    def test_a_clean_chain_verifies(self):
        """REGRESSION.  An untouched trail replays."""
        run_dir = self.make_run()
        bl.BoundedLoop(run_dir, max_iterations=4).run()
        records = bl.read_log(run_dir / bl.FILE_LOG)
        report = bl.verify_chain(records)
        self.assertTrue(report.ok, report.reason)
        self.assertEqual(report.broken_at, None)

    def test_an_edited_record_breaks_the_chain(self):
        """BREAKAGE.  Change a score and the chain catches it."""
        run_dir = self.make_run()
        bl.BoundedLoop(run_dir, max_iterations=4).run()
        records = [dict(r) for r in bl.read_log(run_dir / bl.FILE_LOG)]
        for record in records:
            if record.get("kind") == "iteration":
                record["scores"] = dict(record.get("scores", {}))
                record["scores"]["objective"] = 0.999999
                break
        report = bl.verify_chain(records)
        self.assertFalse(report.ok)
        self.assertIsNotNone(report.broken_at)

    def test_a_rewritten_parent_hash_breaks_the_chain(self):
        """BREAKAGE.  Repointing a record at another parent is caught."""
        run_dir = self.make_run()
        bl.BoundedLoop(run_dir, max_iterations=4).run()
        records = [dict(r) for r in bl.read_log(run_dir / bl.FILE_LOG)]
        records[-1]["parent_hash"] = "b" * 64
        report = bl.verify_chain(records)
        self.assertFalse(report.ok)

    def test_a_removed_record_breaks_the_chain(self):
        """BREAKAGE.  Dropping a record from the middle is caught."""
        run_dir = self.make_run()
        bl.BoundedLoop(run_dir, max_iterations=4).run()
        records = [dict(r) for r in bl.read_log(run_dir / bl.FILE_LOG)]
        del records[2]
        report = bl.verify_chain(records)
        self.assertFalse(report.ok)

    def test_the_log_is_append_only(self):
        """REGRESSION.  A finished chain is archived, never rewritten."""
        run_dir = self.make_run()
        bl.BoundedLoop(run_dir, max_iterations=3).run()
        first = (run_dir / bl.FILE_LOG).read_bytes()
        bl.BoundedLoop(run_dir, max_iterations=3).run()
        archive = sorted((run_dir / bl.DIR_ARCHIVE).iterdir())
        self.assertEqual(len(archive), 1)
        self.assertEqual(archive[0].read_bytes(), first)

    def test_a_second_run_reproduces_the_same_chain(self):
        """REGRESSION.  The same seed gives the same chain, hash for hash."""
        first_dir = self.make_run("first", profile="standard")
        first = bl.BoundedLoop(first_dir).run()
        second_dir = self.make_run("second", profile="standard")
        second = bl.BoundedLoop(second_dir).run()
        self.assertEqual(first.head_hash, second.head_hash)
        self.assertEqual(first.best_objective, second.best_objective)
        self.assertEqual(first.iterations, second.iterations)

    def test_a_second_run_in_the_same_directory_reproduces_the_chain(self):
        """REGRESSION.  Re-running in place gives the same chain again."""
        run_dir = self.make_run()
        first = bl.BoundedLoop(run_dir).run()
        second = bl.BoundedLoop(run_dir).run()
        self.assertEqual(first.head_hash, second.head_hash)

    def test_every_record_carries_the_policy_version(self):
        """REGRESSION.  A reader can tell which policy wrote a record."""
        run_dir = self.make_run()
        bl.BoundedLoop(run_dir, max_iterations=3).run()
        for record in bl.read_log(run_dir / bl.FILE_LOG):
            self.assertEqual(record.get("policy_version"), bl.POLICY_VERSION)

    def test_every_record_carries_the_parent_and_the_child_hash(self):
        """REGRESSION.  The chain is in the record, not beside it."""
        run_dir = self.make_run()
        bl.BoundedLoop(run_dir, max_iterations=3).run()
        records = bl.read_log(run_dir / bl.FILE_LOG)
        self.assertEqual(records[0]["parent_hash"], bl.GENESIS_PARENT_HASH)
        for previous, record in zip(records, records[1:]):
            self.assertEqual(record["parent_hash"], previous["child_hash"])


# =====================================================================
# THE COMMAND LINE
# =====================================================================


class TestTheCommandLine(LoopTestCase):
    def test_the_round_trip(self):
        """REGRESSION.  init, run, log and verify all work together."""
        run_dir = self.scratch / "cli"
        code, out, err = self.cli(["init", str(run_dir), "--profile", "tiny"])
        self.assertEqual(code, 0, err)
        self.assertIn("initialised", out)
        code, out, err = self.cli(["run", str(run_dir)])
        self.assertEqual(code, 0, err)
        self.assertIn("chain          : verifies", out)
        code, out, err = self.cli(["log", str(run_dir)])
        self.assertEqual(code, 0, err)
        self.assertIn("the audit trail", out)
        code, out, err = self.cli(["verify", str(run_dir)])
        self.assertEqual(code, 0, err)
        self.assertIn("RESULT: VERIFIED", out)

    def test_a_failure_is_one_error_line(self):
        """BREAKAGE.  A failure is reported, and briefly."""
        code, out, err = self.cli(["run", str(self.scratch / "nowhere")])
        self.assertNotEqual(code, 0)
        self.assertTrue(err.startswith("ERROR "), err)
        self.assertEqual(len(err.strip().splitlines()), 1, err)

    def test_a_failure_is_never_a_traceback(self):
        """BREAKAGE.  The reader is not shown the author's mistakes."""
        code, out, err = self.cli(["run", str(self.scratch / "nowhere")])
        self.assertNotIn("Traceback", err)
        self.assertNotIn("File \"", err)
        code, out, err = self.cli(["verify", str(self.scratch / "nowhere")])
        self.assertNotEqual(code, 0)
        self.assertNotIn("Traceback", err)

    def test_a_bad_argument_is_one_error_line(self):
        """BREAKAGE.  Even the parser keeps the discipline."""
        code, out, err = self.cli(["init"])
        self.assertNotEqual(code, 0)
        self.assertTrue(err.startswith("ERROR "), err)
        self.assertEqual(len(err.strip().splitlines()), 1, err)

    def test_verify_fails_on_a_tampered_trail(self):
        """BREAKAGE.  verify is the gate, and it is not a rubber stamp."""
        run_dir = self.scratch / "cli"
        self.cli(["init", str(run_dir), "--profile", "tiny"])
        self.cli(["run", str(run_dir)])
        log_path = run_dir / bl.FILE_LOG
        lines = log_path.read_text(encoding="utf-8").splitlines()
        record = json.loads(lines[1])
        record["scores"]["objective"] = 0.999999
        lines[1] = bl.canonical_json(record)
        log_path.write_text(chr(10).join(lines) + chr(10), encoding="utf-8")
        code, out, err = self.cli(["verify", str(run_dir)])
        self.assertNotEqual(code, 0)
        self.assertIn("RESULT: BROKEN", out)
        self.assertTrue(err.startswith("ERROR "), err)

    def test_the_program_runs_as_a_subprocess(self):
        """REGRESSION.  The exit code discipline holds outside the process."""
        script = Path(bl.__file__).resolve()
        finished = subprocess.run(
            [sys.executable, str(script), "--help"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=120,
        )
        self.assertEqual(finished.returncode, 0)
        self.assertIn(b"init", finished.stdout)
        finished = subprocess.run(
            [sys.executable, str(script), "run", str(self.scratch / "nowhere")],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=120,
        )
        self.assertNotEqual(finished.returncode, 0)
        self.assertTrue(finished.stderr.startswith(b"ERROR "))
        self.assertEqual(len(finished.stderr.strip().splitlines()), 1)

    def test_the_selftest_command_passes(self):
        """REGRESSION.  The offline checks pass."""
        code, out, err = self.cli(["selftest"])
        self.assertEqual(code, 0, err + out)
        self.assertIn("checks passed", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
