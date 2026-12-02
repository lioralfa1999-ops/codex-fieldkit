import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evals"))
from compare import compare
import schedule


class ScheduleTests(unittest.TestCase):
    def make_study(self, temporary):
        runtime = temporary / "runtime.json"
        schedule.write_json(runtime, {
            "backend": "test-harness", "model": "fixture-runner", "settings": {"tools": "local"},
        })

        def pack(revision, target):
            entry = target / "fieldkit" / "SKILL.md"
            entry.parent.mkdir(parents=True)
            entry.write_text(revision, encoding="utf-8")
            return revision

        args = argparse.Namespace(case=["document-approval"], runtime=runtime, repetitions=1,
                                  baseline="old-snapshot", candidate="new-snapshot", output_parent=temporary)
        with patch.object(schedule, "pack_from_commit", pack), redirect_stdout(io.StringIO()) as output:
            schedule.prepare(args)
        return Path(output.getvalue().strip()), runtime

    def emit(self, study, key, runtime, status):
        args = argparse.Namespace(study=study, trial_id=key, runtime=runtime, status=status,
                                  evidence="fixture evidence", output=None)
        with redirect_stdout(io.StringIO()) as output:
            schedule.record(args)
        return json.loads(output.getvalue())

    def test_schedule_hides_variant_in_paths_and_record_uses_observed_runtime(self):
        with TemporaryDirectory() as temporary:
            study, runtime = self.make_study(Path(temporary))
            slots = schedule.read_json(study / "schedule.json")
            plan = schedule.read_json(study / "plan.json")
            self.assertEqual(len(slots), 2)
            self.assertTrue(all(key.startswith("trial-") and "baseline" not in key and "candidate" not in key
                                for key in slots))
            baselines = [key for key, slot in slots.items() if slot["variant"] == "baseline"]
            candidates = [key for key, slot in slots.items() if slot["variant"] == "candidate"]
            baseline = self.emit(study, baselines[0], runtime, "pass")
            blocked = self.emit(study, candidates[0], None, "blocked")
            report = compare(plan, [baseline, blocked])
            self.assertEqual(report["comparison_status"], "incomplete")
            self.assertIsNone(report["paired"])

            changed = schedule.read_json(runtime)
            changed["settings"]["tools"] = "changed"
            schedule.write_json(runtime, changed)
            drifted = self.emit(study, candidates[0], runtime, "pass")
            self.assertEqual(drifted["runtime"], changed)
            self.assertEqual(compare(plan, [baseline, drifted])["comparison_status"], "invalid")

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
                schedule.record(argparse.Namespace(study=study, trial_id=key, runtime=runtime,
                                                   status="pass", evidence="fixture ✓", output=output))
            rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
            self.assertEqual({row["trial_id"] for row in rows}, set(plan["trials"]))
            self.assertEqual(compare(plan, rows)["paired"]["both_pass"], 1)


if __name__ == "__main__":
    unittest.main()
