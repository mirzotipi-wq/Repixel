"""Behavioral evidence, preservation, bounded persistence and benchmark safety checks."""

from contextlib import redirect_stderr, redirect_stdout
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".agents/improvement"))
import performance_evaluator as evaluator  # noqa: E402
import prompt_refiner  # noqa: E402
import regression_detector as regression  # noqa: E402
import strategy_optimizer as optimizer  # noqa: E402


BASE = "3d534f256031f365aa4cae520c73baefc994ae42"


def report(identity="001", **changes):
    value = {
        "agent_id": identity,
        "status": "completed",
        "execution_kind": "independent_agent",
        "commands_executed": ["python -m unittest"],
        "tests_executed": ["python -m unittest"],
        "test_results": [{"exit_code": 0}],
        "completion_evidence": ["Fixture evidence"],
        "problems_encountered": [],
        "failed_approaches": [],
    }
    value.update(changes)
    return value


def case(name="latency", value=10.0, direction="lower", **changes):
    value = {
        "name": name,
        "value": value,
        "direction": direction,
        "unit": "ms",
        "protocol": "fixture-v1-cpu-identical-inputs",
        "absolute_tolerance": 0.1,
        "relative_tolerance": 0.01,
        **changes,
    }
    return value


class ImprovementTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="repixel-a004-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.reports = self.root / ".agents/reports/agents"
        self.reports.mkdir(parents=True)
        for name in optimizer.PROTECTED:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / name).read_bytes())

    def write_report(self, value=None, filename="001.json"):
        (self.reports / filename).write_text(json.dumps(value if value is not None else report()))

    def proposal(self):
        return optimizer.propose(self.root, BASE)

    def test_missing_measurement_is_unknown_and_explicit_zero_is_known(self):
        self.write_report()
        self.write_report(
            report("002", execution_metrics={"wall_seconds": 0, "api_cost_usd": 0}), "002.json"
        )
        result = evaluator.evaluate(self.root)
        self.assertEqual(
            result["execution_metrics"]["wall_seconds"],
            {"known_reports": 1, "unknown_reports": 1, "reported_subtotal": 0},
        )
        self.assertIsNone(result["execution_metrics"]["tokens"]["reported_subtotal"])
        self.assertIsNone(result["independently_verified_completion"])

    def test_no_reports_never_implies_accepted_work_or_measured_success(self):
        result = evaluator.evaluate(self.root)
        self.assertEqual(result["reported_execution_count"], 0)
        self.assertIsNone(result["independently_verified_completion"])
        self.assertFalse(self.proposal()["findings"])
        with self.assertRaisesRegex(ValueError, "missing"):
            evaluator.evaluate(self.root, "missing")

    def test_current_structured_failure_and_historical_rework_remain_distinct(self):
        self.write_report(
            report(
                test_results=[{"exit_code": 1}, "Historical 30 tests passed"],
                failed_approaches=["First test failed; next attempt passed."],
            )
        )
        result = evaluator.evaluate(self.root)
        self.assertEqual(
            result["test_result_observations"],
            {"structured_pass": 0, "structured_fail": 1, "unknown": 1},
        )
        self.assertEqual(result["reports_with_failed_approaches"], 1)
        self.assertEqual(result["reports"][0]["failed_approach_observations"], 1)
        self.assertIsNone(result["execution_metrics"]["wall_seconds"]["reported_subtotal"])

    def test_conflicting_success_code_cannot_hide_explicit_failure_counts(self):
        self.write_report(report(test_results=[{"exit_code": 0, "failures": 1}]))
        self.assertEqual(
            evaluator.evaluate(self.root)["test_result_observations"]["structured_fail"], 1
        )

    def test_missing_rework_evidence_is_distinct_from_reported_empty_list(self):
        value = report()
        del value["failed_approaches"]
        self.write_report(value)
        self.assertIsNone(
            evaluator.evaluate(self.root)["reports"][0]["failed_approach_observations"]
        )
        self.write_report()
        self.assertEqual(
            evaluator.evaluate(self.root)["reports"][0]["failed_approach_observations"], 0
        )

    def test_failures_generate_focused_traceable_proposals_and_preserve_template(self):
        self.write_report(
            report(
                problems_encountered=["Repository and worktrees were lost. Cause unknown."],
                failed_approaches=["Timeout deadline preceded handler startup."],
            )
        )
        proposal = self.proposal()
        self.assertEqual(
            {f["pattern"] for f in proposal["findings"]}, {"workspace_recovery", "timeout_startup"}
        )
        ref = proposal["findings"][0]["evidence"][0]
        self.assertIn(".agents/reports/agents/001.json#/", ref["ref"])
        self.assertEqual(ref["sha256"], evaluator.sha256((self.reports / "001.json").read_bytes()))
        original = (self.root / optimizer.PROTECTED[-1]).read_text()
        refined = proposal["prompt_refinement"]
        self.assertEqual(refined["original_template"], original)
        self.assertTrue(refined["proposed_template"].startswith(original))
        self.assertEqual(len(refined["instructions"]), 2)
        self.assertEqual(proposal["status"], "proposed")
        self.assertFalse(proposal["activation_supported"])
        self.assertTrue(proposal["rollback_instructions"])

    def test_no_evidence_produces_no_speculative_prompt_change(self):
        self.assertEqual(prompt_refiner.refine("Original\n", [])["proposed_template"], "Original\n")

    def test_actual_recovered_reports_produce_supported_patterns_without_cost_inference(self):
        result = optimizer.propose(
            ROOT, BASE, audits=[".agents/reports/audits/workspace_recovery.md"]
        )
        self.assertTrue(
            {"workspace_recovery", "timeout_startup", "cli_option_order"}.issubset(
                {finding["pattern"] for finding in result["findings"]}
            )
        )
        self.assertGreaterEqual(result["assessment"]["report_count"], 3)
        for finding in result["findings"]:
            self.assertTrue(
                any("/agents/00" in evidence["ref"] for evidence in finding["evidence"])
            )
        self.assertEqual(
            result["protected_files"][optimizer.PROTECTED[0]]["sha256"],
            evaluator.sha256((ROOT / optimizer.PROTECTED[0]).read_bytes()),
        )

    def test_repeat_proposal_and_save_are_deterministic_and_idempotent(self):
        self.write_report()
        first, second = self.proposal(), self.proposal()
        self.assertEqual(first, second)
        saved = optimizer.save_proposal(self.root, first)
        history = self.root / optimizer.HISTORY
        contents, mtime = history.read_bytes(), history.stat().st_mtime_ns
        repeated = optimizer.save_proposal(self.root, second)
        self.assertTrue(saved["new_history_entry"])
        self.assertFalse(repeated["new_history_entry"])
        self.assertEqual(contents, history.read_bytes())
        self.assertEqual(mtime, history.stat().st_mtime_ns)
        self.assertEqual(len(contents.splitlines()), 1)

    def test_changed_evidence_creates_new_version_and_preserves_previous(self):
        self.write_report()
        original = self.proposal()
        first = optimizer.save_proposal(self.root, original)
        raw = (self.root / first["path"]).read_bytes()
        self.write_report(report(failed_approaches=["Timeout before handler startup."]))
        changed = self.proposal()
        self.assertNotEqual(original["proposal_id"], changed["proposal_id"])
        optimizer.save_proposal(self.root, changed)
        self.assertEqual((self.root / first["path"]).read_bytes(), raw)
        self.assertEqual(len((self.root / optimizer.HISTORY).read_text().splitlines()), 2)

    def test_saving_cannot_modify_protected_gates_limits_or_original_prompt(self):
        original = {name: (self.root / name).read_bytes() for name in optimizer.PROTECTED}
        optimizer.save_proposal(self.root, self.proposal())
        for name, raw in original.items():
            self.assertEqual((self.root / name).read_bytes(), raw)

    def test_gate_fingerprint_change_blocks_saving_stale_proposal(self):
        proposal = self.proposal()
        path = self.root / optimizer.PROTECTED[0]
        path.write_bytes(path.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "Protected artifact changed"):
            optimizer.save_proposal(self.root, proposal)
        self.assertFalse((self.root / optimizer.HISTORY).exists())

    def test_changed_source_evidence_blocks_saving_stale_proposal(self):
        self.write_report()
        proposal = self.proposal()
        self.write_report(report(status="partial"))
        with self.assertRaisesRegex(ValueError, "Source evidence changed"):
            optimizer.save_proposal(self.root, proposal)

    def test_symlink_output_directory_cannot_redirect_writes(self):
        proposal = self.proposal()
        outside = self.root / "outside"
        outside.mkdir()
        (self.root / ".agents/improvement").mkdir()
        (self.root / ".agents/improvement/proposals").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "Symlink"):
            optimizer.save_proposal(self.root, proposal)
        self.assertFalse(list(outside.iterdir()))

    def test_tampered_or_approved_document_cannot_be_saved(self):
        proposal = self.proposal()
        proposal["status"] = "approved"
        proposal["proposal_id"] = evaluator.sha256(
            evaluator.canonical({k: v for k, v in proposal.items() if k != "proposal_id"}).encode()
        )
        with self.assertRaises(ValueError):
            optimizer.save_proposal(self.root, proposal)
        proposal = self.proposal()
        proposal["rollback_instructions"] = []
        with self.assertRaises(ValueError):
            optimizer.save_proposal(self.root, proposal)

    def test_interrupted_history_write_is_repaired_on_idempotent_retry(self):
        proposal = self.proposal()
        original_write = optimizer.atomic_write

        def fail_history(path, raw):
            if path.name.endswith(".jsonl"):
                raise OSError("Injected history write interruption")
            original_write(path, raw)

        with mock.patch.object(optimizer, "atomic_write", side_effect=fail_history):
            with self.assertRaises(OSError):
                optimizer.save_proposal(self.root, proposal)
        self.assertEqual(len(list((self.root / ".agents/improvement/proposals").glob("*.json"))), 1)
        saved = optimizer.save_proposal(self.root, proposal)
        self.assertTrue(saved["new_history_entry"])
        self.assertEqual(len((self.root / optimizer.HISTORY).read_text().splitlines()), 1)

    def test_history_limit_blocks_new_proposal_but_not_duplicate(self):
        proposal = self.proposal()
        optimizer.save_proposal(self.root, proposal)
        with mock.patch.object(optimizer, "MAX_HISTORY", 1):
            optimizer.save_proposal(self.root, proposal)
            self.write_report()
            with self.assertRaisesRegex(ValueError, "History limit"):
                optimizer.save_proposal(self.root, self.proposal())
        self.assertEqual(len((self.root / optimizer.HISTORY).read_text().splitlines()), 1)

    def test_corrupt_history_and_existing_proposal_fail_closed(self):
        proposal = self.proposal()
        saved = optimizer.save_proposal(self.root, proposal)
        target = self.root / saved["path"]
        target.write_text("tampered")
        with self.assertRaisesRegex(ValueError, "content mismatch"):
            optimizer.save_proposal(self.root, proposal)
        target.write_text(evaluator.canonical(proposal))
        (self.root / optimizer.HISTORY).write_text('{"proposal_id":NaN}\n')
        with self.assertRaises(ValueError):
            optimizer.save_proposal(self.root, proposal)

    def test_strict_json_rejects_duplicates_and_nonfinite_evidence(self):
        for raw in ('{"a":1,"a":2}', '{"a":NaN}', '{"a":Infinity}', '{"a":1e999}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                evaluator.strict_json(raw)
        for bad in (-1, True, float("inf"), 10**400):
            with self.subTest(bad=str(bad)[:20]), self.assertRaises(ValueError):
                evaluator.finite_nonnegative(bad)

    def test_malformed_and_duplicate_report_fields_are_rejected(self):
        for changes in (
            {"test_results": "passed"},
            {"commands_executed": "ran"},
            {"failed_approaches": "none"},
            {"execution_metrics": None},
        ):
            self.write_report(report(**changes))
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                evaluator.evaluate(self.root)
        self.write_report()
        self.write_report(filename="002.json")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            evaluator.evaluate(self.root)

    def test_input_count_bytes_traversal_and_symlinks_are_bounded(self):
        self.write_report()
        with mock.patch.object(evaluator, "MAX_REPORTS", 0), self.assertRaises(ValueError):
            evaluator.evaluate(self.root)
        with self.assertRaises(ValueError):
            evaluator.read_bytes(self.root, ".agents/reports/agents/001.json", limit=1)
        for name in ("../escape", str(self.root / "absolute")):
            with self.subTest(name=name), self.assertRaises(ValueError):
                evaluator.confined(self.root, name)
        link = self.reports / "002.json"
        link.symlink_to(self.reports / "001.json")
        with self.assertRaisesRegex(ValueError, "Symlink"):
            evaluator.evaluate(self.root)
        with self.assertRaisesRegex(ValueError, "Audit count"):
            evaluator.evaluate(self.root, audits=["missing"] * 11)

    def test_cli_inspects_and_saves_only_proposals(self):
        self.write_report()
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = optimizer.main(
                ["propose", "--root", str(self.root), "--base-commit", BASE, "--save"]
            )
        self.assertEqual(code, 0, err.getvalue())
        self.assertEqual(json.loads(out.getvalue())["status"], "proposed")
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(optimizer.main(["inspect", "--root", str(self.root), "--save"]), 2)
            self.assertEqual(optimizer.main(["propose", "--root", str(self.root)]), 2)


class RegressionTests(unittest.TestCase):
    def compare(self, a, b):
        return regression.compare_cases([a], [b])

    def test_lower_and_higher_better_directions(self):
        self.assertTrue(self.compare(case(), case(value=9))["passed"])
        lower = self.compare(case(), case(value=11))
        self.assertFalse(lower["passed"])
        self.assertEqual(lower["cases"][0]["status"], "regressed")
        self.assertTrue(
            self.compare(case(direction="higher"), case(direction="higher", value=11))["passed"]
        )
        self.assertFalse(
            self.compare(case(direction="higher"), case(direction="higher", value=9))["passed"]
        )

    def test_explicit_absolute_relative_and_zero_tolerances(self):
        a = case(value=100, relative_tolerance=0.02, absolute_tolerance=1)
        self.assertTrue(self.compare(a, {**a, "value": 102})["passed"])
        self.assertFalse(self.compare(a, {**a, "value": 103})["passed"])
        a = case(value=0, absolute_tolerance=0, relative_tolerance=0)
        self.assertTrue(self.compare(a, a)["passed"])
        self.assertFalse(self.compare(a, {**a, "value": 0.0001})["passed"])
        a = case(value=1, absolute_tolerance=0.1, relative_tolerance=0)
        self.assertTrue(self.compare(a, {**a, "value": 1.1})["passed"])

    def test_missing_data_and_empty_benchmarks_fail_closed(self):
        for baseline, candidate in (([], []), ([case()], []), ([], [case()])):
            with self.subTest(baseline=baseline, candidate=candidate):
                self.assertFalse(regression.compare_cases(baseline, candidate)["passed"])
        for key in (
            "value",
            "direction",
            "absolute_tolerance",
            "relative_tolerance",
            "protocol",
            "unit",
        ):
            b = case()
            del b[key]
            self.assertFalse(self.compare(case(), b)["passed"])

    def test_incompatible_protocol_units_directions_and_tolerances_block(self):
        for changes in (
            {"protocol": "different"},
            {"protocol": ""},
            {"unit": "seconds"},
            {"direction": "higher"},
            {"absolute_tolerance": 100},
        ):
            with self.subTest(changes=changes):
                result = self.compare(case(), case(**changes))
                self.assertFalse(result["passed"])
                self.assertEqual(
                    result["cases"][0]["status"], "incompatible_protocol_or_definition"
                )

    def test_nan_infinity_bool_and_negative_tolerances_are_rejected(self):
        for key in ("value", "absolute_tolerance", "relative_tolerance"):
            for bad in (float("nan"), float("inf"), -float("inf"), True, 10**400):
                with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                    self.compare(case(), case(**{key: bad}))
        for key in ("absolute_tolerance", "relative_tolerance"):
            with self.assertRaises(ValueError):
                self.compare(case(**{key: -1}), case(**{key: -1}))

    def test_duplicate_cases_and_overflow_arithmetic_are_rejected(self):
        with self.assertRaises(ValueError):
            regression.compare_cases([case(), case()], [case()])
        with self.assertRaises(ValueError):
            self.compare(case(value=1e308), case(value=-1e308))
        with self.assertRaises(ValueError):
            regression.compare_cases([case()] * 1001, [])

    def test_comparison_does_not_mutate_measurements_or_tolerances(self):
        baseline, candidate = [case()], [case(value=9)]
        original = copy.deepcopy((baseline, candidate))
        regression.compare_cases(baseline, candidate)
        self.assertEqual((baseline, candidate), original)


if __name__ == "__main__":
    unittest.main()
