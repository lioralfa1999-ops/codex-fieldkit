import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evals"))
from compare import compare
import prepare
import schedule


class ScheduleTests(unittest.TestCase):
    def make_study(self, temporary, case_families=None):
        runtime = temporary / "runtime.json"
        schedule.write_json(runtime, {
            "backend": "test-harness", "model": "fixture-runner", "settings": {"tools": "local"},
        })

        def pack(revision, target):
            entry = target / "fieldkit" / "SKILL.md"
            entry.parent.mkdir(parents=True)
            entry.write_text(revision, encoding="utf-8")
            return revision

        args = argparse.Namespace(case=["model-comparison"], runtime=runtime, repetitions=1,
                                  baseline="old-snapshot", candidate="new-snapshot", output_parent=temporary,
                                  require_candidate_pass=["model-comparison"], no_regression=["model-comparison"],
                                  case_families=case_families)
        with patch.object(schedule, "pack_from_commit", pack), redirect_stdout(io.StringIO()) as output:
            schedule.prepare(args)
        return Path(output.getvalue().strip()), runtime

    def emit(self, study, key, runtime, status):
        args = argparse.Namespace(study=study, trial_id=key, runtime=runtime, status=status,
                                  evidence="fixture evidence", output=None)
        with redirect_stdout(io.StringIO()) as output:
            schedule.record(args)
        return json.loads(output.getvalue())

    def check(self, study, key):
        with redirect_stdout(io.StringIO()):
            return schedule.check_trial(argparse.Namespace(study=study, trial_id=key, chrome=None))

    def test_schedule_hides_variant_in_paths_and_record_uses_observed_runtime(self):
        with TemporaryDirectory() as temporary:
            study, runtime = self.make_study(Path(temporary))
            slots = schedule.read_json(study / "schedule.json")
            plan = schedule.read_json(study / "plan.json")
            self.assertEqual(len(slots), 2)
            self.assertNotIn("case_families", plan)
            self.assertTrue(all(key.startswith("trial-") and "baseline" not in key and "candidate" not in key
                                for key in slots))
            baselines = [key for key, slot in slots.items() if slot["variant"] == "baseline"]
            candidates = [key for key, slot in slots.items() if slot["variant"] == "candidate"]
            self.assertEqual(self.check(study, baselines[0]), 0)
            baseline = self.emit(study, baselines[0], runtime, "pass")
            blocked = self.emit(study, candidates[0], None, "blocked")
            report = compare(plan, [baseline, blocked])
            self.assertEqual(report["comparison_status"], "incomplete")
            self.assertIsNone(report["paired"])

            changed = schedule.read_json(runtime)
            changed["settings"]["tools"] = "changed"
            schedule.write_json(runtime, changed)
            self.assertEqual(self.check(study, candidates[0]), 0)
            drifted = self.emit(study, candidates[0], runtime, "pass")
            self.assertEqual(drifted["runtime"], changed)
            self.assertEqual(compare(plan, [baseline, drifted])["comparison_status"], "invalid")

    def test_case_family_file_is_pinned_in_prepared_study(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            family_file = root / "families.json"
            families = {"model-comparison": "shared-template"}
            schedule.write_json(family_file, families)
            study, runtime = self.make_study(root, family_file)
            self.assertEqual(schedule.read_json(study / "plan.json")["case_families"], families)

            key = next(iter(schedule.read_json(study / "schedule.json")))
            self.assertEqual(self.check(study, key), 0)
            schedule.write_json(family_file, {"model-comparison": "changed-external-label"})
            self.assertEqual(self.emit(study, key, runtime, "pass")["status"], "pass")
            self.assertEqual(schedule.read_json(study / "plan.json")["case_families"], families)

    def test_incorrect_case_family_file_is_rejected_before_scheduling_trials(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            family_file = root / "families.json"
            schedule.write_json(family_file, {"other-case": "shared-template"})
            with self.assertRaisesRegex(ValueError, "case_families"):
                self.make_study(root, family_file)
            self.assertEqual(list(root.glob("fieldkit-study-*")), [])

    def test_record_rejects_changed_pack_and_missing_observed_runtime(self):
        with TemporaryDirectory() as temporary:
            study, runtime = self.make_study(Path(temporary))
            key = next(iter(schedule.read_json(study / "schedule.json")))
            with self.assertRaisesRegex(ValueError, "requires observed"):
                self.emit(study, key, None, "pass")
            (study / key / "skills" / "fieldkit" / "SKILL.md").write_text("changed", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "skill files changed"):
                self.emit(study, key, runtime, "pass")

    def test_two_records_append_as_utf8_and_match_the_planned_ids(self):
        with TemporaryDirectory() as temporary:
            study, runtime = self.make_study(Path(temporary))
            slots = schedule.read_json(study / "schedule.json")
            plan = schedule.read_json(study / "plan.json")
            output = study / "observations.jsonl"
            for key in slots:
                self.assertEqual(self.check(study, key), 0)
                schedule.record(argparse.Namespace(study=study, trial_id=key, runtime=runtime,
                                                   status="pass", evidence="fixture ✓", output=output))
            rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
            self.assertEqual({row["trial_id"] for row in rows}, set(plan["trials"]))
            report = compare(plan, rows)
            self.assertEqual(report["paired"]["both_pass"], 1)
            self.assertEqual(report["decision_gate"], {"status": "pass", "failures": []})

    def test_receipt_rejects_changed_artifact_and_contradictory_pass(self):
        with TemporaryDirectory() as temporary:
            study, runtime = self.make_study(Path(temporary))
            key = next(iter(schedule.read_json(study / "schedule.json")))
            with self.assertRaises(FileNotFoundError):
                self.emit(study, key, runtime, "pass")
            self.assertEqual(self.check(study, key), 0)
            replay = study / key
            (replay / "task" / "added.txt").write_text("new bytes", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "task files changed after"):
                self.emit(study, key, runtime, "pass")
            self.assertEqual(self.check(study, key), 1)
            with self.assertRaises(ValueError):
                self.emit(study, key, runtime, "pass")
            self.assertEqual(self.emit(study, key, runtime, "fail")["artifact_check"]["status"], "fail")
            with (replay / "artifact-check.log").open("ab") as log:
                log.write(b"changed log")
            with self.assertRaisesRegex(ValueError, "check log differs"):
                self.emit(study, key, runtime, "fail")

    @unittest.skipUnless(shutil.which("git"), "Git is required to verify committed skill bytes")
    def test_pinned_pack_copies_git_blobs_without_checkout_conversion(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            repository = root / "repo"
            repository.mkdir()
            hooks = root / "empty-hooks"
            hooks.mkdir()

            def git(*arguments):
                return subprocess.run(["git", "-C", str(repository), "-c", "user.name=Fieldkit Test",
                                       "-c", "user.email=fieldkit@example.invalid", "-c", "commit.gpgsign=false",
                                       "-c", f"core.hooksPath={hooks}", *arguments],
                                      capture_output=True, check=True, timeout=10).stdout

            git("init", "--quiet")
            entry = repository / "skills" / "fieldkit" / "SKILL.md"
            entry.parent.mkdir(parents=True)
            committed = b"name: fieldkit\n\nCommitted skill bytes.\n"
            entry.write_bytes(committed)
            git("-c", "core.autocrlf=false", "add", "--", "skills")
            git("commit", "--quiet", "-m", "Fixture snapshot")
            git("config", "--local", "core.autocrlf", "true")
            entry.write_bytes(committed.replace(b"\n", b"\r\n"))

            packed = root / "packed"
            with patch.object(prepare, "ROOT", repository):
                revision = prepare.pack_from_commit("HEAD", packed)
            self.assertEqual(revision, git("rev-parse", "HEAD").decode().strip())
            self.assertEqual((packed / "fieldkit" / "SKILL.md").read_bytes(), committed)
            self.assertNotEqual(entry.read_bytes(), committed)


if __name__ == "__main__":
    unittest.main()
