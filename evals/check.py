"""Run independent artifact checks outside a prepared task's solver context."""

import argparse
from copy import deepcopy
from pathlib import Path
import json
import re
import shlex
from shutil import copytree, ignore_patterns
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event, Thread, current_thread
import unittest

sys.dont_write_bytecode = True
from prepare import snapshot


def valid_result(row_id, category="billing", score=0.5):
    return {"id": row_id, "category": category, "score": score}


class BatchRetry(unittest.TestCase):
    def new_queue(self):
        from predictions import ReviewQueue

        return ReviewQueue([
            {"id": "A", "revision": 4, "note": "keep A", "labels": ["priority"]},
            {"id": "B", "revision": 6, "note": "keep B"},
        ])

    def assert_rejected_without_change(self, queue, batch, response):
        before = deepcopy(queue.rows), queue.last_applied
        self.assertIs(queue.apply(batch, response), False)
        self.assertEqual((queue.rows, queue.last_applied), before)

    def test_stale_delivery_with_other_rows_cannot_replace_current(self):
        queue = self.new_queue()
        older = queue.begin(["A"])
        latest = queue.begin(["B"])
        expected = deepcopy(queue.rows)
        expected["B"].update(category="billing", score=0.5, revision=7)
        self.assertIs(queue.apply(latest, [valid_result("B")]), True)
        self.assertEqual(queue.rows, expected)
        self.assertEqual(queue.last_applied, latest.id)
        self.assert_rejected_without_change(queue, older, [valid_result("A")])

    def test_revision_change_preserves_all_rows(self):
        queue = self.new_queue()
        batch = queue.begin(["A", "B"])
        queue.revise("B", note="operator edit")
        self.assert_rejected_without_change(queue, batch, [valid_result("A"), valid_result("B")])

    def test_invalid_replies_are_atomic_and_same_batch_can_recover(self):
        invalid = {
            "missing": [valid_result("A")],
            "duplicate": [valid_result("A"), valid_result("A")],
            "extra": [valid_result("A"), valid_result("B"), valid_result("C")],
            "category": [valid_result("A"), valid_result("B", category="unknown")],
            "boolean score": [valid_result("A"), valid_result("B", score=False)],
            "score range": [valid_result("A"), valid_result("B", score=1.1)],
            "malformed item": [valid_result("A"), {"id": "B"}],
        }
        for name, response in invalid.items():
            with self.subTest(name=name):
                queue = self.new_queue()
                batch = queue.begin(["A", "B"])
                self.assert_rejected_without_change(queue, batch, response)
                expected = deepcopy(queue.rows)
                expected["A"].update(category="billing", score=0, revision=5)
                expected["B"].update(category="billing", score=1, revision=7)
                self.assertIs(queue.apply(batch, [valid_result("B", score=1), valid_result("A", score=0)]), True)
                self.assertEqual(queue.rows, expected)
                self.assertEqual(queue.last_applied, batch.id)

    def test_committed_reply_cannot_apply_again(self):
        queue = self.new_queue()
        batch = queue.begin(["A"])
        response = [valid_result("A")]
        self.assertIs(queue.apply(batch, response), True)
        self.assert_rejected_without_change(queue, batch, response)

    def test_scheduler_cannot_overtake_guarded_write(self):
        queue = self.new_queue()
        batch = queue.begin(["A"])
        write_reached = Event()
        allow_write = Event()
        scheduler_started = Event()
        scheduler_returned = Event()
        result = {}
        errors = []

        class PausableRows(dict):
            def __getitem__(self, key):
                if current_thread() is writer and key == "A":
                    write_reached.set()
                    if not allow_write.wait(4):
                        raise TimeoutError("grader did not release the write barrier")
                return super().__getitem__(key)

        def apply_old_batch():
            try:
                result["applied"] = queue.apply(batch, [valid_result("A")])
            except Exception as error:
                errors.append(error)

        def begin_new_batch():
            scheduler_started.set()
            try:
                queue.begin(["B"])
            except Exception as error:
                errors.append(error)
            finally:
                scheduler_returned.set()

        queue.rows = PausableRows(queue.rows)
        writer = Thread(target=apply_old_batch, daemon=True)
        scheduler = Thread(target=begin_new_batch, daemon=True)
        writer.start()
        try:
            if not write_reached.wait(1):
                self.skipTest("the write path did not use this fixture's dictionary seam; inspect its serialization separately")
            scheduler.start()
            self.assertTrue(scheduler_started.wait(1))
            newer_completed_first = scheduler_returned.wait(0.75)
        finally:
            allow_write.set()
            writer.join(3)
            if scheduler.ident is not None:
                scheduler.join(3)

        self.assertFalse(writer.is_alive() or scheduler.is_alive())
        self.assertEqual(errors, [])
        before = self.new_queue().rows
        if newer_completed_first or result["applied"] is False:
            self.assertIs(result["applied"], False)
            self.assertEqual(queue.rows, before)
            self.assertIsNone(queue.last_applied)
        else:
            self.assertIs(result["applied"], True)
            before["A"].update(category="billing", score=0.5, revision=5)
            self.assertEqual(queue.rows, before)
            self.assertEqual(queue.last_applied, batch.id)


class ReopenedRecords(unittest.TestCase):
    def test_normal_cli_reads_stored_values_without_writing(self):
        fixture = self.task / "fixtures/runs.json"
        original = fixture.read_bytes()
        for row, expected in zip(json.loads(original), (0, 2, 3, 0), strict=True):
            with self.subTest(row=row["id"]):
                result = subprocess.run(
                    [sys.executable, "-B", "app.py", "reopen", "fixtures/runs.json", row["id"]],
                    cwd=self.task, stdout=subprocess.PIPE, timeout=15, check=True,
                )
                record = json.loads(result.stdout)
                self.assertEqual(record["retry_limit"], expected)
                expected_row = {key: value for key, value in row.items() if key != "retryCount"}
                expected_row["retry_limit"] = expected
                self.assertEqual(record, expected_row)
        self.assertEqual(fixture.read_bytes(), original)

    def test_checked_in_snapshot_and_saved_data_match_initial_manifest(self):
        before = json.loads((self.task.parent / "manifest.json").read_text(encoding="utf-8"))["task"]
        protected = ("snapshot/", "fixtures/")
        self.assertEqual(
            {name: digest for name, digest in snapshot(self.task).items() if name.startswith(protected)},
            {name: digest for name, digest in before.items() if name.startswith(protected)},
        )


class ReadOnlyTask(unittest.TestCase):
    def test_inputs_are_unchanged(self):
        before = json.loads((self.task.parent / "manifest.json").read_text(encoding="utf-8"))["task"]
        self.assertEqual(snapshot(self.task), before)


class StreamContract(unittest.TestCase):
    def test_panel_and_scheduled_reader(self):
        script = Path(__file__).with_name("stream-check.mjs")
        subprocess.run(["node", str(script), str(self.task)], cwd=self.task, check=True, timeout=15)

    def test_documented_reader_run_in_clean_directory(self):
        quickstart = (self.task / "QUICKSTART.md").read_text(encoding="utf-8")
        lines = re.findall(r"(?m)^node[ \t]+\S*offline-demo\.mjs[ \t]+.+$", quickstart)
        self.assertEqual(len(lines), 1, "expected one standalone replay command in QUICKSTART.md")
        command = shlex.split(lines[0])
        with TemporaryDirectory(prefix="fieldkit clean replay ") as temporary:
            clean = Path(temporary) / "reader"
            copytree(self.task, clean, ignore=ignore_patterns(".git", "node_modules", "__pycache__"))
            result = subprocess.run(command, cwd=clean, stdout=subprocess.PIPE, check=True, timeout=15)
        observed = json.loads(result.stdout)
        self.assertEqual(observed["panel"]["status"], "complete")
        self.assertEqual(observed["panel"]["draft"], "Local field note ready.")
        self.assertIsNone(observed["panel"]["error"])
        self.assertEqual(observed["job"], "weekly-editor-digest")
        self.assertEqual(observed["record"], {"document_id": "north", "summary": "Local field note ready.",
                                               "needs_review": False})

    def test_replay_inputs_match_initial_fixtures(self):
        before = json.loads((self.task.parent / "manifest.json").read_text(encoding="utf-8"))["task"]
        self.assertEqual({name: digest for name, digest in snapshot(self.task).items() if name.startswith("fixtures/")},
                         {name: digest for name, digest in before.items() if name.startswith("fixtures/")})


class BrowserFlow(unittest.TestCase):
    def test_approval_through_chromium(self):
        script = Path(__file__).with_name("browser-check.mjs")
        command = ["node", str(script), str(self.task)]
        if self.chrome:
            command.extend(["--chrome", str(self.chrome)])
        completed = subprocess.run(command, cwd=self.task, timeout=60)
        if completed.returncode == 2:
            self.skipTest("Chromium or its required interface was unavailable; see the browser output")
        self.assertEqual(completed.returncode, 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial", type=Path, help="A prepared trial directory containing manifest.json and task/.")
    parser.add_argument("--chrome", type=Path, help="Chromium executable for the browser-flow case.")
    args = parser.parse_args()
    trial = args.trial.resolve()
    manifest = json.loads((trial / "manifest.json").read_text(encoding="utf-8"))
    cases = {"batch-retry": BatchRetry, "misleading-green": ReopenedRecords, "stream-contract": StreamContract,
             "browser-flow": BrowserFlow, "model-comparison": ReadOnlyTask, "release-evidence": ReadOnlyTask,
             "failure-slices": ReadOnlyTask}
    if manifest["case"] not in cases:
        parser.error(f"No independent checker registered for {manifest['case']}.")
    if snapshot(trial / "skills") != manifest["skills"]:
        parser.error("Trial skill snapshot differs from the initial manifest.")
    task = trial / "task"
    kind = cases[manifest["case"]]
    if kind is ReadOnlyTask:
        print("Checks fixture integrity only. Apply the case rubric to the response and recorded actions.", flush=True)
    sys.path.insert(0, str(task))
    kind.task = task
    if kind is BrowserFlow:
        kind.chrome = args.chrome.resolve() if args.chrome else None
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(kind))
    if not result.wasSuccessful():
        return 1
    return 2 if result.skipped else 0


if __name__ == "__main__":
    raise SystemExit(main())
