import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from hashlib import sha256


SCRIPT = Path(__file__).resolve().parents[1] / "evals" / "compare.py"
SPEC = importlib.util.spec_from_file_location("fieldkit_compare", SCRIPT)
comparison = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(comparison)


def make_plan(cases=None, repetitions=3, schema_version=1):
    selected = {"stable": "1" * 64, "varied": "2" * 64} if cases is None else cases
    trials = {
        f"{case}-{repetition}-{variant}": {"case": case, "repetition": repetition, "variant": variant}
        for case in selected for repetition in range(1, repetitions + 1) for variant in comparison.VARIANTS
    }
    plan = {
        "schema_version": schema_version,
        "cases": selected,
        "variants": {"baseline": "a" * 64, "candidate": "b" * 64},
        "runtime": {"backend": "runner-1", "model": "model-1", "settings": {"effort": "medium", "seed": 10}},
        "repetitions": repetitions,
        "trials": trials,
    }
    if schema_version == 2:
        plan["grader_sha256"] = "d" * 64
    return plan


def observation(plan, case, repetition, variant, status="pass"):
    return {
        "case": case,
        "repetition": repetition,
        "variant": variant,
        "trial_id": f"{case}-{repetition}-{variant}",
        "task_sha256": plan["cases"][case],
        "skills_sha256": plan["variants"][variant],
        "runtime": deepcopy(plan["runtime"]),
        "status": status,
        "evidence": "Synthetic result from a controlled test.",
    }


def artifact_check(plan, row, status):
    return {
        "schema_version": 1,
        "trial_id": row["trial_id"],
        "plan_sha256": sha256(json.dumps(plan, sort_keys=True).encode("utf-8")).hexdigest(),
        "task_sha256": row["task_sha256"],
        "skills_sha256": row["skills_sha256"],
        "artifact_sha256": "e" * 64,
        "grader_sha256": plan["grader_sha256"],
        "log_sha256": "f" * 64,
        "status": status,
    }


def receipted_observations(plan, schedules):
    rows = []
    for case, schedule in schedules.items():
        for repetition, pair in enumerate(schedule, 1):
            for variant, status in zip(comparison.VARIANTS, pair, strict=True):
                row = observation(plan, case, repetition, variant, status)
                row["artifact_check"] = artifact_check(plan, row, status)
                rows.append(row)
    return rows


class ComparisonTests(unittest.TestCase):
    def run_cli(self, plan, rows, *, encoding="utf-8"):
        with tempfile.TemporaryDirectory(prefix="fieldkit-test-compare-") as folder:
            plan_path = Path(folder) / "plan.json"
            observations = Path(folder) / "observations.jsonl"
            plan_path.write_text(json.dumps(plan), encoding=encoding)
            observations.write_text("".join(row + "\n" for row in rows), encoding=encoding)
            return subprocess.run([sys.executable, "-B", str(SCRIPT), str(plan_path), str(observations)],
                                  capture_output=True, text=True, timeout=10)

    def test_known_pairs_and_repeat_consistency_using_unordered_observations(self):
        plan = make_plan()
        rows = []
        schedules = {
            "stable": [("pass", "pass")] * 3,
            "varied": [("fail", "pass"), ("pass", "fail"), ("fail", "fail")],
        }
        for case, schedule in schedules.items():
            for repetition, pair in enumerate(schedule, 1):
                rows.extend(observation(plan, case, repetition, arm, status)
                            for arm, status in zip(comparison.VARIANTS, pair, strict=True))

        result = comparison.compare(plan, reversed(rows))
        self.assertEqual(result["comparison_status"], "complete")
        self.assertEqual(result["planned_pairs"], 6)
        self.assertEqual(result["evaluable_pairs"], 6)
        self.assertEqual(result["paired"], {"wins": 1, "ties": 4, "losses": 1, "both_pass": 3, "both_fail": 1})
        self.assertEqual(result["cases"]["stable"]["consistency"], {"baseline": "all_pass", "candidate": "all_pass"})
        self.assertEqual(result["cases"]["varied"]["consistency"], {"baseline": "mixed", "candidate": "mixed"})
        self.assertEqual(result["outcomes"]["candidate"], {"pass": 4, "fail": 2, "blocked": 0, "missing": 0, "invalid": 0})
        self.assertFalse(result["same_skill_snapshot"])
        self.assertNotIn("family_summary", result)

    def test_completed_failures_still_form_a_comparable_aa_pair(self):
        plan = make_plan(cases={"one": "1" * 64}, repetitions=1)
        plan["variants"]["candidate"] = plan["variants"]["baseline"]
        rows = [observation(plan, "one", 1, arm, "fail") for arm in comparison.VARIANTS]

        finished = self.run_cli(plan, map(json.dumps, rows))
        self.assertEqual(finished.returncode, 0, finished.stderr)
        report = json.loads(finished.stdout)
        self.assertTrue(report["same_skill_snapshot"])
        self.assertEqual(report["evidence_provenance"], "declared")
        self.assertEqual(report["decision_gate"], {"status": "not_declared", "failures": []})
        self.assertEqual(report["paired"]["both_fail"], 1)
        self.assertEqual(report["cases"]["one"]["consistency"], {"baseline": "all_fail", "candidate": "all_fail"})

    def test_missing_and_blocked_do_not_become_failures_or_select_a_winner(self):
        plan = make_plan(cases={"one": "1" * 64}, repetitions=2)
        blocked = observation(plan, "one", 1, "candidate", "blocked")
        blocked.update(runtime=None, evidence="Preflight could not start the selected model.")
        rows = [observation(plan, "one", 1, "baseline", "fail"), blocked,
                observation(plan, "one", 2, "baseline", "fail")]

        finished = self.run_cli(plan, map(json.dumps, rows))
        self.assertEqual(finished.returncode, 2, finished.stderr)
        report = json.loads(finished.stdout)
        self.assertEqual(report["comparison_status"], "incomplete")
        self.assertIsNone(report["paired"])
        self.assertEqual(report["evaluable_pairs"], 0)
        self.assertEqual(report["outcomes"]["baseline"]["fail"], 2)
        self.assertEqual(report["outcomes"]["candidate"]["fail"], 0)
        self.assertEqual(report["blocked"], [{"case": "one", "repetition": 1, "variant": "candidate"}])
        self.assertEqual(report["missing"], [{"case": "one", "repetition": 2, "variant": "candidate"}])

    def test_partial_success_does_not_select_a_winner(self):
        plan = make_plan(cases={"one": "1" * 64}, repetitions=2)
        rows = [observation(plan, "one", 1, "baseline", "fail"), observation(plan, "one", 1, "candidate")]

        report = comparison.compare(plan, rows)
        self.assertEqual(report["comparison_status"], "incomplete")
        self.assertEqual(report["evaluable_pairs"], 1)
        self.assertIsNone(report["paired"])
        self.assertIsNone(report["cases"]["one"]["paired"])

    def test_duplicate_key_and_reused_trial_invalidate_results(self):
        plan = make_plan(cases={"one": "1" * 64}, repetitions=1)
        baseline = observation(plan, "one", 1, "baseline")
        candidate = observation(plan, "one", 1, "candidate")

        repeated = comparison.compare(plan, [baseline, candidate, deepcopy(baseline)])
        self.assertEqual(repeated["comparison_status"], "invalid")
        self.assertEqual(repeated["outcomes"]["baseline"]["invalid"], 1)
        self.assertEqual(repeated["evaluable_pairs"], 0)
        self.assertIn("duplicate", repeated["errors"][0]["reason"])

        candidate["trial_id"] = baseline["trial_id"]
        replayed = comparison.compare(plan, [baseline, candidate])
        self.assertEqual(replayed["comparison_status"], "invalid")
        self.assertIsNone(replayed["paired"])
        self.assertEqual(replayed["outcomes"]["baseline"]["invalid"], 1)
        self.assertEqual(replayed["outcomes"]["candidate"]["invalid"], 1)
        self.assertEqual(replayed["errors"], [{"line": 2, "reason": "reused trial_id"}])

    def test_forged_and_swapped_trial_ids_invalidate_the_claimed_slots(self):
        plan = make_plan(cases={"one": "1" * 64}, repetitions=1)
        baseline = observation(plan, "one", 1, "baseline")
        candidate = observation(plan, "one", 1, "candidate")
        forged = comparison.compare(plan, [baseline, {**candidate, "trial_id": "forged-new-id"}])
        self.assertEqual(forged["comparison_status"], "invalid")
        self.assertEqual(forged["errors"], [{"line": 2, "reason": "unscheduled trial_id"}])
        self.assertEqual(forged["outcomes"]["candidate"]["invalid"], 1)
        self.assertIsNone(forged["paired"])

        baseline["trial_id"], candidate["trial_id"] = candidate["trial_id"], baseline["trial_id"]
        swapped = comparison.compare(plan, [baseline, candidate])
        self.assertEqual(swapped["comparison_status"], "invalid")
        self.assertEqual(swapped["evaluable_pairs"], 0)
        self.assertEqual([error["reason"] for error in swapped["errors"]],
                         ["trial_id belongs to a different planned slot"] * 2)

    def test_plan_requires_one_trial_id_for_every_scheduled_slot(self):
        plan = make_plan(cases={"one": "1" * 64}, repetitions=1)
        with self.assertRaisesRegex(ValueError, "one ID per expected slot"):
            comparison.validate_plan({**plan, "trials": {"id": plan["trials"]["one-1-baseline"]}})

        duplicate = {"id-1": plan["trials"]["one-1-baseline"], "id-2": plan["trials"]["one-1-baseline"]}
        with self.assertRaisesRegex(ValueError, "multiple trial IDs"):
            comparison.validate_plan({**plan, "trials": duplicate})

        unknown_slot = {**plan["trials"], "one-1-candidate": {"case": "different", "repetition": 1,
                                                               "variant": "candidate"}}
        with self.assertRaisesRegex(ValueError, "unplanned case"):
            comparison.validate_plan({**plan, "trials": unknown_slot})

    def test_unregistered_rows_do_not_enter_the_pairing(self):
        plan = make_plan(cases={"one": "1" * 64}, repetitions=1)
        for field, bad in (("case", "other"), ("repetition", 2), ("repetition", True), ("variant", "other")):
            with self.subTest(field=field, value=bad):
                row = observation(plan, "one", 1, "candidate")
                row[field] = bad
                report = comparison.compare(plan, [row])
                self.assertEqual(report["comparison_status"], "invalid")
                self.assertEqual(report["evaluable_pairs"], 0)
                self.assertIn("unplanned", report["errors"][0]["reason"])

    def test_controls_and_fingerprints_are_checked_for_each_attempt(self):
        plan = make_plan(cases={"one": "1" * 64}, repetitions=1)
        mutations = [
            ("task_sha256", "f" * 64), ("skills_sha256", "f" * 64),
            ("runtime", {**plan["runtime"], "backend": "runner-2"}),
            ("runtime", {**plan["runtime"], "model": "model-2"}),
            ("runtime", {**plan["runtime"], "settings": {"effort": "medium", "seed": 10.0}}),
            ("runtime", None), ("status", "skipped"), ("elapsed_seconds", float("inf")),
        ]
        for field, bad in mutations:
            with self.subTest(field=field, value=bad):
                row = observation(plan, "one", 1, "candidate")
                row[field] = bad
                report = comparison.compare(plan, [row])
                self.assertEqual(report["comparison_status"], "invalid")
                self.assertEqual(report["outcomes"]["candidate"]["invalid"], 1)
                self.assertNotIn({"case": "one", "repetition": 1, "variant": "candidate"}, report["missing"])
                self.assertIn(field, report["errors"][0]["reason"])

    def test_evidence_is_required_for_all_outcomes(self):
        plan = make_plan(cases={"one": "1" * 64}, repetitions=1)
        for status in comparison.OUTCOMES:
            with self.subTest(status=status):
                row = observation(plan, "one", 1, "candidate", status)
                if status == "blocked":
                    row["runtime"] = None
                row["evidence"] = "   "
                blank = comparison.compare(plan, [row])
                self.assertEqual(blank["comparison_status"], "invalid")
                self.assertIn("evidence", blank["errors"][0]["reason"])
                self.assertEqual(blank["outcomes"]["candidate"]["invalid"], 1)

                del row["evidence"]
                missing = comparison.compare(plan, [row])
                self.assertEqual(missing["comparison_status"], "invalid")
                self.assertIn("missing required fields", missing["errors"][0]["reason"])
                self.assertEqual(missing["outcomes"]["candidate"]["invalid"], 1)

    def test_cli_accepts_utf8_bom_at_start_of_each_file(self):
        plan = make_plan(cases={"one": "1" * 64}, repetitions=1)
        rows = [observation(plan, "one", 1, arm) for arm in comparison.VARIANTS]

        finished = self.run_cli(plan, map(json.dumps, rows), encoding="utf-8-sig")
        self.assertEqual(finished.returncode, 0, finished.stderr)
        self.assertEqual(json.loads(finished.stdout)["paired"]["both_pass"], 1)

    def test_reject_malformed_json_and_duplicate_object_keys(self):
        plan = make_plan(cases={"one": "1" * 64}, repetitions=1)
        bad_lines = ["{not-json}", '{"status":"pass","status":"fail"}', '{"elapsed_seconds":NaN}']
        for invalid in bad_lines:
            with self.subTest(line=invalid):
                finished = self.run_cli(plan, [invalid])
                self.assertEqual(finished.returncode, 1)
                self.assertIn("observation line 1", finished.stderr)
                self.assertFalse(finished.stdout)

    def test_empty_and_unrecorded_plan_settings_are_rejected(self):
        plan = make_plan()
        with self.assertRaisesRegex(ValueError, "repetitions"):
            comparison.validate_plan({**plan, "repetitions": True})
        for field, empty in (("backend", "unknown"), ("model", "default"), ("settings", {})):
            with self.subTest(field=field):
                updated = {**plan, "runtime": {**plan["runtime"], field: empty}}
                with self.assertRaisesRegex(ValueError, f"runtime {field}"):
                    comparison.validate_plan(updated)

    def test_nested_controls_require_resolved_values(self):
        for bad in (None, "", " UNAVAILABLE ", "auto", "Pending", "tbd"):
            with self.subTest(value=bad):
                plan = make_plan(cases={"one": "1" * 64}, repetitions=1)
                row = observation(plan, "one", 1, "baseline")
                row["runtime"]["settings"]["tools"] = [{"policy": bad}]
                report = comparison.compare(plan, [row])
                self.assertEqual(report["comparison_status"], "invalid")
                self.assertIn("runtime settings", report["errors"][0]["reason"])

                plan["runtime"] = row["runtime"]
                with self.assertRaisesRegex(ValueError, "runtime settings"):
                    comparison.validate_plan(plan)

        plan = make_plan(cases={"one": "1" * 64}, repetitions=1)
        plan["runtime"]["settings"] = {"tools": [], "temperature": 0, "cache": False, "seed": "not-applicable"}
        rows = [observation(plan, "one", 1, variant) for variant in comparison.VARIANTS]
        self.assertEqual(comparison.compare(plan, rows)["comparison_status"], "complete")

    def test_schema_two_requires_a_pinned_grader(self):
        plan = make_plan(schema_version=2)
        with self.assertRaisesRegex(ValueError, "missing required fields"):
            comparison.validate_plan({key: value for key, value in plan.items() if key != "grader_sha256"})
        with self.assertRaisesRegex(ValueError, "grader_sha256"):
            comparison.validate_plan({**plan, "grader_sha256": "D" * 64})
        with self.assertRaisesRegex(ValueError, "unsupported plan schema_version"):
            comparison.validate_plan({**plan, "schema_version": True})
        with self.assertRaisesRegex(ValueError, "contains unknown fields"):
            comparison.validate_plan({**plan, "schema_version": 1})

    def test_schema_two_reports_a_bound_pass_and_a_rubric_failure(self):
        plan = make_plan(cases={"one": "1" * 64}, repetitions=1, schema_version=2)
        baseline = observation(plan, "one", 1, "baseline", "fail")
        candidate = observation(plan, "one", 1, "candidate", "pass")
        baseline["artifact_check"] = artifact_check(plan, baseline, "pass")
        candidate["artifact_check"] = artifact_check(plan, candidate, "pass")

        finished = self.run_cli(plan, map(json.dumps, [baseline, candidate]))
        self.assertEqual(finished.returncode, 0, finished.stderr)
        report = json.loads(finished.stdout)
        self.assertEqual(report["evidence_provenance"], "artifact-check-receipt")
        self.assertEqual(report["decision_gate"], {"status": "not_declared", "failures": []})
        self.assertEqual(report["paired"]["wins"], 1)
        self.assertIn("Rubric judgments are declared", report["scope"])

    def test_schema_two_requires_receipts_and_rejects_contradictory_verdicts(self):
        plan = make_plan(cases={"one": "1" * 64}, repetitions=1, schema_version=2)
        for status in ("pass", "fail"):
            with self.subTest(missing_receipt_for=status):
                row = observation(plan, "one", 1, "candidate", status)
                report = comparison.compare(plan, [row])
                self.assertEqual(report["comparison_status"], "invalid")
                self.assertIn("artifact_check is required", report["errors"][0]["reason"])

        for row_status, check_status in (("pass", "fail"), ("pass", "blocked"), ("fail", "blocked"),
                                         ("blocked", "pass"), ("blocked", "fail")):
            with self.subTest(row_status=row_status, check_status=check_status):
                row = observation(plan, "one", 1, "candidate", row_status)
                row["artifact_check"] = artifact_check(plan, row, check_status)
                report = comparison.compare(plan, [row])
                self.assertEqual(report["comparison_status"], "invalid")
                self.assertIsNone(report["paired"])
                self.assertIn("status contradicts", report["errors"][0]["reason"])

    def test_schema_two_counts_bound_failures_and_keeps_blockers_incomplete(self):
        plan = make_plan(cases={"one": "1" * 64}, repetitions=1, schema_version=2)
        baseline = observation(plan, "one", 1, "baseline", "fail")
        baseline["artifact_check"] = artifact_check(plan, baseline, "fail")
        candidate = observation(plan, "one", 1, "candidate", "blocked")
        candidate["runtime"] = None

        report = comparison.compare(plan, [baseline, candidate])
        self.assertEqual(report["comparison_status"], "incomplete")
        self.assertEqual(report["outcomes"]["baseline"]["fail"], 1)
        self.assertEqual(report["outcomes"]["candidate"]["blocked"], 1)
        candidate["artifact_check"] = artifact_check(plan, candidate, "blocked")
        self.assertEqual(comparison.compare(plan, [baseline, candidate]), report)

    def test_schema_two_rejects_receipts_from_a_different_trial_or_plan(self):
        plan = make_plan(cases={"one": "1" * 64}, repetitions=1, schema_version=2)
        baseline = observation(plan, "one", 1, "baseline")
        candidate = observation(plan, "one", 1, "candidate")
        baseline["artifact_check"] = artifact_check(plan, baseline, "pass")
        candidate["artifact_check"] = baseline["artifact_check"]
        replayed = comparison.compare(plan, [baseline, candidate])
        self.assertEqual(replayed["comparison_status"], "invalid")
        self.assertIn("artifact_check trial_id", replayed["errors"][0]["reason"])

        updated_plan = deepcopy(plan)
        updated_plan["runtime"]["settings"]["seed"] = 11
        baseline["runtime"] = deepcopy(updated_plan["runtime"])
        stale = comparison.compare(updated_plan, [baseline])
        self.assertEqual(stale["comparison_status"], "invalid")
        self.assertIn("artifact_check plan_sha256", stale["errors"][0]["reason"])

    def test_schema_two_checks_receipt_shape_and_digests(self):
        plan = make_plan(cases={"one": "1" * 64}, repetitions=1, schema_version=2)
        row = observation(plan, "one", 1, "candidate")
        receipt = artifact_check(plan, row, "pass")
        mutations = (("task_sha256", "0" * 64), ("skills_sha256", "0" * 64), ("grader_sha256", "0" * 64),
                     ("artifact_sha256", "not a digest"), ("log_sha256", None), ("schema_version", True))
        for field, changed in mutations:
            with self.subTest(field=field):
                with self.assertRaisesRegex(ValueError, field):
                    comparison.validate_artifact_check({**receipt, field: changed}, row, plan)
        with self.assertRaisesRegex(ValueError, "missing required fields"):
            comparison.validate_artifact_check({key: value for key, value in receipt.items() if key != "log_sha256"},
                                               row, plan)
        with self.assertRaisesRegex(ValueError, "contains unknown fields"):
            comparison.validate_artifact_check({**receipt, "extra": "value"}, row, plan)

    def test_decision_gate_reports_critical_regression_when_totals_are_even(self):
        plan = make_plan(cases={"routine": "1" * 64, "critical": "2" * 64}, schema_version=2)
        plan["decision_policy"] = {"required_candidate_cases": ["critical"], "no_regression_cases": ["critical"]}
        rows = receipted_observations(plan, {
            "routine": [("fail", "pass"), ("pass", "pass"), ("pass", "pass")],
            "critical": [("fail", "fail"), ("pass", "fail"), ("pass", "pass")],
        })

        finished = self.run_cli(plan, map(json.dumps, rows))
        self.assertEqual(finished.returncode, 0, finished.stderr)
        report = json.loads(finished.stdout)
        self.assertEqual(report["comparison_status"], "complete")
        self.assertEqual(report["paired"]["wins"], 1)
        self.assertEqual(report["paired"]["losses"], 1)
        self.assertEqual(report["decision_gate"], {
            "status": "fail",
            "failures": [
                {"case": "critical", "criterion": "required_candidate_cases", "repetitions": [1, 2]},
                {"case": "critical", "criterion": "no_regression_cases", "repetitions": [2]},
            ],
        })

    def test_decision_gate_passes_when_the_declared_criteria_are_met(self):
        plan = make_plan(repetitions=1, schema_version=2)
        plan["decision_policy"] = {"required_candidate_cases": ["stable"], "no_regression_cases": ["varied"]}
        for pair in (("pass", "pass"), ("fail", "fail")):
            with self.subTest(no_regression_pair=pair):
                rows = receipted_observations(plan, {"stable": [("pass", "pass")], "varied": [pair]})
                report = comparison.compare(plan, rows)
                self.assertEqual(report["decision_gate"], {"status": "pass", "failures": []})

    def test_decision_gate_is_unresolved_if_the_comparison_cannot_be_completed(self):
        plan = make_plan(repetitions=1, schema_version=2)
        plan["decision_policy"] = {"required_candidate_cases": ["stable"], "no_regression_cases": []}
        rows = receipted_observations(plan, {"stable": [("pass", "pass")], "varied": [("pass", "pass")]})
        invalid = {key: value for key, value in rows[-1].items() if key != "artifact_check"}
        blocked = {**invalid, "status": "blocked", "runtime": None}
        for status, outcome in (("incomplete", []), ("incomplete", [blocked]), ("invalid", [invalid])):
            with self.subTest(status=status, outcome=outcome):
                report = comparison.compare(plan, rows[:-1] + outcome)
                self.assertEqual(report["comparison_status"], status)
                self.assertEqual(report["decision_gate"], {"status": "unresolved", "failures": []})

    def test_decision_gate_keeps_a_confirmed_failure_when_unrelated_trials_are_missing(self):
        plan = make_plan(repetitions=1, schema_version=2)
        plan["decision_policy"] = {"required_candidate_cases": ["stable"], "no_regression_cases": ["stable"]}
        baseline, candidate = receipted_observations(plan, {"stable": [("pass", "fail")]})

        blocked = observation(plan, "varied", 1, "candidate", "blocked")
        blocked["runtime"] = None
        for unrelated in ([], [blocked]):
            with self.subTest(unrelated=unrelated):
                process = self.run_cli(plan, map(json.dumps, [baseline, candidate, *unrelated]))
                self.assertEqual(process.returncode, 2, process.stderr)
                report = json.loads(process.stdout)
                self.assertEqual(report["comparison_status"], "incomplete")
                self.assertIsNone(report["paired"])
                self.assertEqual(report["decision_gate"], {
                    "status": "fail",
                    "failures": [
                        {"case": "stable", "criterion": "required_candidate_cases", "repetitions": [1]},
                        {"case": "stable", "criterion": "no_regression_cases", "repetitions": [1]},
                    ],
                })

    def test_candidate_failure_proves_absolute_gate_only_without_matching_baseline(self):
        plan = make_plan(repetitions=2, schema_version=2)
        for required in ([], ["stable"]):
            with self.subTest(required=required):
                plan["decision_policy"] = {"required_candidate_cases": required, "no_regression_cases": ["stable"]}
                series = receipted_observations(plan, {"stable": [("pass", "fail"), ("pass", "pass")]})
                failure = {"case": "stable", "criterion": "required_candidate_cases", "repetitions": [1]}
                report = comparison.compare(plan, [series[1], series[2]])
                self.assertEqual(report["comparison_status"], "incomplete")
                self.assertEqual(report["decision_gate"], {
                    "status": "fail" if required else "unresolved", "failures": [failure] if required else [],
                })

    def test_invalid_study_keeps_the_gate_unresolved_even_with_a_recorded_failure(self):
        plan = make_plan(repetitions=1, schema_version=2)
        plan["decision_policy"] = {"required_candidate_cases": ["stable"], "no_regression_cases": []}
        rows = receipted_observations(plan, {"stable": [("pass", "fail")], "varied": [("pass", "pass")]})
        rows[-1]["artifact_check"]["grader_sha256"] = "0" * 64
        report = comparison.compare(plan, rows)
        self.assertEqual(report["comparison_status"], "invalid")
        self.assertEqual(report["decision_gate"], {"status": "unresolved", "failures": []})

    def test_decision_policy_requires_exact_criteria_and_unique_planned_cases(self):
        plan = make_plan(schema_version=2)
        empty = {"required_candidate_cases": [], "no_regression_cases": []}
        invalid_policies = (
            (None, "must be an object"),
            ({"required_candidate_cases": ["stable"]}, "missing required fields"),
            ({**empty, "other": ["stable"]}, "contains unknown fields"),
            ({**empty, "no_regression_cases": "stable"}, "must be a list"),
            ({**empty, "required_candidate_cases": ["unknown"]}, "only planned cases"),
            ({**empty, "required_candidate_cases": [["stable"]]}, "only planned cases"),
            ({**empty, "no_regression_cases": ["stable", "stable"]}, "unique cases"),
            (empty, "at least one planned case"),
        )
        for policy, error in invalid_policies:
            with self.subTest(policy=policy), self.assertRaisesRegex(ValueError, error):
                comparison.validate_plan({**plan, "decision_policy": policy})
        with self.assertRaisesRegex(ValueError, "contains unknown fields"):
            comparison.validate_plan({**make_plan(), "decision_policy": {**empty, "no_regression_cases": ["stable"]}})

    def test_decision_policy_is_bound_to_artifact_receipts(self):
        plan = make_plan(cases={"one": "1" * 64}, repetitions=1, schema_version=2)
        plan["decision_policy"] = {"required_candidate_cases": ["one"], "no_regression_cases": []}
        rows = receipted_observations(plan, {"one": [("pass", "pass")]})
        revised = {**plan, "decision_policy": {"required_candidate_cases": [], "no_regression_cases": ["one"]}}

        report = comparison.compare(revised, rows)
        self.assertEqual(report["comparison_status"], "invalid")
        self.assertEqual(report["decision_gate"], {"status": "unresolved", "failures": []})
        self.assertIn("artifact_check plan_sha256", report["errors"][0]["reason"])

    def test_equal_family_weighting_can_reverse_the_pooled_effect(self):
        related = {f"case-{number}": [("fail", "pass")] for number in range(6)}
        schedules = {**related, "review": [("pass", "fail")], "recovery": [("pass", "fail")]}
        plan = make_plan(cases={case: "1" * 64 for case in schedules}, repetitions=1, schema_version=2)
        plan["case_families"] = {**dict.fromkeys(related, "shared"), "review": "review", "recovery": "recovery"}
        rows = receipted_observations(plan, schedules)

        completed = self.run_cli(plan, map(json.dumps, reversed(rows)))
        self.assertEqual(completed.returncode, 0, completed.stderr)
        report = json.loads(completed.stdout)
        self.assertEqual(report["evaluable_pairs"], 8)
        self.assertEqual(report["paired"], {"wins": 6, "ties": 0, "losses": 2, "both_pass": 0, "both_fail": 0})
        summary = report["family_summary"]
        self.assertEqual(summary["case_count"], 8)
        self.assertEqual(summary["family_count"], 3)
        self.assertEqual(summary["families"]["shared"], {
            "case_count": 6, "pair_count": 6,
            "paired": {"wins": 6, "ties": 0, "losses": 0, "both_pass": 0, "both_fail": 0},
            "pass_rate_difference": {"numerator": 1, "denominator": 1, "percentage_points": 100.0},
        })
        negative = {"numerator": -1, "denominator": 1, "percentage_points": -100.0}
        self.assertEqual(summary["families"]["review"]["pass_rate_difference"], negative)
        self.assertEqual(summary["families"]["recovery"]["pass_rate_difference"], negative)
        self.assertEqual(summary["equal_family_pass_rate_difference"],
                         {"numerator": -1, "denominator": 3, "percentage_points": float(-100 / 3)})

    def test_family_difference_counts_ties_and_repetitions_in_the_denominator(self):
        plan = make_plan(repetitions=3, schema_version=2)
        plan["case_families"] = {"stable": "common", "varied": "common"}
        rows = receipted_observations(plan, {
            "stable": [("fail", "pass"), ("pass", "pass"), ("fail", "fail")],
            "varied": [("pass", "pass"), ("fail", "pass"), ("pass", "fail")],
        })

        summary = comparison.compare(plan, rows)["family_summary"]
        self.assertEqual(summary["families"]["common"]["pair_count"], 6)
        self.assertEqual(summary["equal_family_pass_rate_difference"],
                         {"numerator": 1, "denominator": 6, "percentage_points": float(100 / 6)})

    def test_family_summary_is_withheld_for_incomplete_and_invalid_studies(self):
        plan = make_plan(repetitions=1, schema_version=2)
        plan["case_families"] = {"stable": "workflow", "varied": "separate"}
        plan["decision_policy"] = {"required_candidate_cases": ["stable"], "no_regression_cases": []}
        rows = receipted_observations(plan, {"stable": [("pass", "fail")], "varied": [("pass", "pass")]})
        missing = comparison.compare(plan, rows[:-1])
        self.assertEqual(missing["comparison_status"], "incomplete")
        self.assertEqual(missing["decision_gate"]["status"], "fail")
        self.assertIsNone(missing["family_summary"])

        blocked = observation(plan, "varied", 1, "candidate", "blocked")
        blocked["runtime"] = None
        incomplete = comparison.compare(plan, [*rows[:-1], blocked])
        self.assertEqual(incomplete["comparison_status"], "incomplete")
        self.assertEqual(incomplete["decision_gate"]["status"], "fail")
        self.assertIsNone(incomplete["family_summary"])

        invalid = comparison.compare(plan, [*rows, rows[-1]])
        self.assertEqual(invalid["comparison_status"], "invalid")
        self.assertEqual(invalid["decision_gate"]["status"], "unresolved")
        self.assertIsNone(invalid["family_summary"])

    def test_family_assignment_must_cover_planned_cases_exactly(self):
        plan = make_plan(schema_version=2)
        valid = {"stable": "common", "varied": "common"}
        for assignment in (None, [], {}, {"stable": "common"}, {**valid, "other": "family"},
                           {**valid, "stable": ""}, {**valid, "stable": " family"},
                           {**valid, "stable": "family "}, {**valid, "stable": True},
                           {**valid, "stable": ["family"]}):
            with self.subTest(assignment=assignment), self.assertRaisesRegex(ValueError, "case_families"):
                comparison.validate_plan({**plan, "case_families": assignment})
        with self.assertRaisesRegex(ValueError, "contains unknown fields"):
            comparison.validate_plan({**make_plan(), "case_families": valid})

    def test_family_assignment_is_bound_to_artifact_receipts(self):
        plan = make_plan(repetitions=1, schema_version=2)
        plan["case_families"] = {"stable": "workflow", "varied": "workflow"}
        rows = receipted_observations(plan, {"stable": [("pass", "pass")], "varied": [("pass", "pass")]})
        revised = {**plan, "case_families": {**plan["case_families"], "varied": "independent"}}
        report = comparison.compare(revised, rows)
        self.assertEqual(report["comparison_status"], "invalid")
        self.assertIn("artifact_check plan_sha256", report["errors"][0]["reason"])
        self.assertIsNone(report["family_summary"])


if __name__ == "__main__":
    unittest.main()
