import argparse
from concurrent.futures import ThreadPoolExecutor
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
import observation_log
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

    def record_command(self, study, key, runtime, output, evidence="fixture evidence"):
        return [sys.executable, "-B", "-X", "utf8", schedule.__file__, "record", str(study), key,
                "--runtime", str(runtime), "--status", "pass", "--evidence", evidence, "--output", str(output)]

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

    def test_cli_retry_and_conflict_preserve_legacy_log_bytes(self):
        with TemporaryDirectory() as temporary:
            study, runtime = self.make_study(Path(temporary))
            first, second = schedule.read_json(study / "schedule.json")
            self.assertEqual(self.check(study, first), 0)
            self.assertEqual(self.check(study, second), 0)
            row = self.emit(study, first, runtime, "pass")
            for index, ending in enumerate((b"", b"\r\n")):
                with self.subTest(ending=ending):
                    output = study / f"observations-{index}.jsonl"
                    old = b"\xef\xbb\xbf" + json.dumps(row, sort_keys=True).encode("utf-8") + ending
                    output.write_bytes(old)
                    call = self.record_command(study, first, runtime, output)
                    replay = subprocess.run(call, capture_output=True, timeout=20)
                    self.assertEqual(replay.returncode, 0, replay.stderr)
                    self.assertEqual(output.read_bytes(), old)

                    call = self.record_command(study, first, runtime, output, evidence="different evidence")
                    conflict = subprocess.run(call, capture_output=True, timeout=20)
                    self.assertNotEqual(conflict.returncode, 0)
                    self.assertIn(b"conflicts with the saved result", conflict.stderr)
                    self.assertEqual(output.read_bytes(), old)

                    call = self.record_command(study, second, runtime, output)
                    addition = subprocess.run(call, capture_output=True, timeout=20)
                    self.assertEqual(addition.returncode, 0, addition.stderr)
                    result = output.read_bytes()
                    self.assertTrue(result.startswith(old + (b"" if ending else b"\n")))
                    self.assertTrue(result.endswith(b"\n"))
                    rows = [json.loads(line) for line in result.decode("utf-8-sig").splitlines()]
                    self.assertEqual([saved["trial_id"] for saved in rows], [first, second])

    def test_concurrent_cli_writers_leave_one_row_per_trial(self):
        with TemporaryDirectory() as temporary:
            study, runtime = self.make_study(Path(temporary))
            first, second = schedule.read_json(study / "schedule.json")
            self.assertEqual(self.check(study, first), 0)
            self.assertEqual(self.check(study, second), 0)
            output = study / "observations.jsonl"

            def record(key):
                call = self.record_command(study, key, runtime, output)
                return subprocess.run(call, capture_output=True, timeout=20)

            with ThreadPoolExecutor(max_workers=4) as workers:
                results = list(workers.map(record, [first, second, first, second]))
            for result in results:
                self.assertEqual(result.returncode, 0, result.stderr)
            rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
            self.assertCountEqual([row["trial_id"] for row in rows], [first, second])
            self.assertEqual(compare(schedule.read_json(study / "plan.json"), rows)["comparison_status"], "complete")

    def test_process_exit_releases_lock_without_removing_sidecar(self):
        with TemporaryDirectory() as temporary:
            output = Path(temporary) / "observations.jsonl"
            lock_path = output.with_name(output.name + ".lock")
            child_code = (
                "import sys\n"
                "from pathlib import Path\n"
                "from observation_log import locked\n"
                "with locked(Path(sys.argv[1])):\n"
                "    print('locked', flush=True)\n"
                "    sys.stdin.read()\n"
            )
            command = [sys.executable, "-B", "-X", "utf8", "-c", child_code, str(output)]
            with subprocess.Popen(command, cwd=Path(schedule.__file__).parent, text=True, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE) as holder:
                with ThreadPoolExecutor(max_workers=1) as reader:
                    ready = reader.submit(holder.stdout.readline)
                    try:
                        self.assertEqual(ready.result(timeout=10).strip(), "locked")
                        with patch.object(observation_log, "monotonic", side_effect=(0, 6)):
                            with self.assertRaisesRegex(TimeoutError, "observation log lock"):
                                with observation_log.locked(output):
                                    self.fail("Acquired the lock while the child held it")
                    finally:
                        if holder.poll() is None:
                            holder.kill()
                        holder.wait(timeout=10)
            self.assertTrue(lock_path.is_file())
            with observation_log.locked(output):
                self.assertTrue(lock_path.is_file())

    def test_malformed_or_duplicate_existing_log_is_never_overwritten(self):
        with TemporaryDirectory() as temporary:
            study, runtime = self.make_study(Path(temporary))
            plan = schedule.read_json(study / "plan.json")
            first, second = plan["trials"]
            result = self.emit(study, first, None, "blocked")
            line = (json.dumps(result) + "\n").encode("utf-8")
            conflicting_slot = (json.dumps({**result, "trial_id": second}) + "\n").encode("utf-8")
            output = study / "observations.jsonl"
            args = argparse.Namespace(study=study, trial_id=second, runtime=None, status="blocked",
                                      evidence="blocked", output=output)
            for contents, error in ((b"\xff", "valid UTF-8"), (line + b"{", "line 2"), (b"{}\n", "line 1"),
                                    (line + line, "duplicate trial ID"),
                                    (line + conflicting_slot, "duplicate planned slot")):
                with self.subTest(error=error):
                    output.write_bytes(contents)
                    with self.assertRaisesRegex(ValueError, error):
                        schedule.record(args)
                    self.assertEqual(output.read_bytes(), contents)

    def test_replace_failure_leaves_previous_log_intact_and_retryable(self):
        with TemporaryDirectory() as temporary:
            study, runtime = self.make_study(Path(temporary))
            first, second = schedule.read_json(study / "schedule.json")
            output = study / "observations.jsonl"
            row = self.emit(study, first, None, "blocked")
            before = json.dumps(row).encode("utf-8")
            output.write_bytes(before)
            args = argparse.Namespace(study=study, trial_id=second, runtime=None, status="blocked",
                                      evidence="blocked", output=output)
            with patch.object(observation_log.os, "replace", side_effect=OSError("replacement denied")):
                with self.assertRaisesRegex(OSError, "replacement denied"):
                    schedule.record(args)
            self.assertEqual(output.read_bytes(), before)
            self.assertEqual(list(study.glob(".observations.jsonl.*.tmp")), [])
            schedule.record(args)
            self.assertTrue(output.read_bytes().startswith(before + b"\n"))

    def test_runtime_drift_can_be_recorded_without_blocking_later_rows(self):
        with TemporaryDirectory() as temporary:
            study, runtime = self.make_study(Path(temporary))
            first, second = schedule.read_json(study / "schedule.json")
            output = study / "observations.jsonl"
            preset = schedule.read_json(runtime)
            changed = {**preset, "model": "different-observed-model"}
            for key, config in ((first, changed), (second, preset)):
                self.assertEqual(self.check(study, key), 0)
                schedule.write_json(runtime, config)
                schedule.record(argparse.Namespace(study=study, trial_id=key, runtime=runtime,
                                                   status="pass", evidence="observed", output=output))
            rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
            self.assertEqual([row["runtime"] for row in rows], [changed, preset])
            result = compare(schedule.read_json(study / "plan.json"), rows)
            self.assertEqual(result["comparison_status"], "invalid")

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
