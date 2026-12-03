"""Verify durable checkpoint recovery through the public trial API."""

import argparse
from codecs import BOM_UTF8
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest


STUDY = "support-evaluation"
TRIALS = ["calibration-b", "review-a", "replay-c", "audit-z"]


def observation(trial, status="pass", evidence="Verified with the local checker"):
    return {"study_id": STUDY, "trial_id": trial, "status": status, "evidence": evidence}


def encode(row):
    return json.dumps(row, ensure_ascii=False).encode("utf-8")


class CheckpointContract(unittest.TestCase):
    def setUp(self):
        from checkpoint import Checkpoint

        self.checkpoint = Checkpoint
        directory = TemporaryDirectory(prefix="fieldkit-resume-check-")
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "observations.jsonl"

    def open_checkpoint(self):
        return self.checkpoint({"study_id": STUDY, "trials": list(TRIALS)}, self.path)

    def test_unrecorded_trials_remain_pending_despite_a_completed_progress_summary(self):
        claimed = {"state": "complete", "completed_trial_ids": list(TRIALS)}
        for missing in (True, False):
            with self.subTest(missing=missing):
                if not missing:
                    self.path.write_bytes(b"")
                self.assertEqual(self.open_checkpoint().pending(claimed), TRIALS)
                if missing:
                    self.assertFalse(self.path.exists())
                else:
                    self.assertEqual(self.path.read_bytes(), b"")

    def test_retry_after_reopen_preserves_exact_bytes_and_does_not_add_a_second_row(self):
        earlier = observation("review-a", "fail", "A retry produced a different field")
        self.assertEqual(self.open_checkpoint().record(earlier), "recorded")
        saved = self.path.read_bytes()
        self.assertTrue(saved)

        replay = dict(reversed(list(earlier.items())))
        self.assertEqual(self.open_checkpoint().record(replay), "already_recorded")
        self.assertEqual(self.path.read_bytes(), saved)
        self.assertEqual(self.open_checkpoint().pending(), ["calibration-b", "replay-c", "audit-z"])

    def test_existing_observation_cannot_be_replaced_by_conflicting_evidence(self):
        original = observation("review-a")
        self.path.write_bytes(encode(original) + b"\n")
        saved = self.path.read_bytes()
        for conflicting in ({**original, "status": "fail"}, {**original, "evidence": "Another checker result"}):
            with self.subTest(conflicting=conflicting):
                with self.assertRaises(ValueError):
                    self.open_checkpoint().record(conflicting)
                self.assertEqual(self.path.read_bytes(), saved)

    def test_append_preserves_legacy_bytes_and_uses_physical_json_lines(self):
        first = observation("audit-z", "blocked", "Ébauche\u2028doit être vérifiée")
        second = observation("calibration-b", "fail", "Output did not match")
        newest = observation("replay-c", "pass", "Recepción verificada")
        previous = BOM_UTF8 + encode(first) + b"\r\n" + encode(second)
        self.path.write_bytes(previous)

        self.assertEqual(self.open_checkpoint().record(newest), "recorded")
        saved = self.path.read_bytes()
        self.assertTrue(saved.startswith(previous))
        with self.path.open(encoding="utf-8-sig") as stream:
            self.assertEqual([json.loads(line) for line in stream], [first, second, newest])
        self.assertEqual(self.open_checkpoint().pending(), ["review-a"])

    def test_same_checkpoint_rereads_sequential_writes_and_keeps_plan_order(self):
        checkpoint = self.open_checkpoint()
        self.assertEqual(checkpoint.pending(), TRIALS)

        later = observation("audit-z", "blocked")
        earlier = observation("review-a", "fail")
        self.path.write_bytes(encode(later) + b"\n" + encode(earlier) + b"\n")
        progress = {"state": "complete", "completed_trial_ids": ["replay-c", "calibration-b"]}
        self.assertEqual(checkpoint.pending(progress), ["calibration-b", "replay-c"])
        saved = self.path.read_bytes()
        self.assertEqual(checkpoint.record(later), "already_recorded")
        self.assertEqual(self.path.read_bytes(), saved)

    def test_bad_saved_evidence_prevents_both_recording_and_pending_reconciliation(self):
        valid = observation("review-a")
        prefix = encode(valid) + b"\n"
        invalid = (
            b"{unfinished\n",
            b"\xff\n",
            encode([]) + b"\n",
            encode({**observation("audit-z"), "study_id": "another-study"}) + b"\n",
            encode(observation("trial-outside-plan")) + b"\n",
            encode(observation("audit-z", "unknown")) + b"\n",
            encode(observation("audit-z", evidence="  ")) + b"\n",
            encode(valid) + b"\n",
            encode({**valid, "status": "fail"}) + b"\n",
        )
        for contents in invalid:
            with self.subTest(contents=contents):
                saved = prefix + contents
                self.path.write_bytes(saved)
                checkpoint = self.open_checkpoint()
                with self.assertRaises(ValueError):
                    checkpoint.pending({"state": "complete"})
                self.assertEqual(self.path.read_bytes(), saved)
                with self.assertRaises(ValueError):
                    checkpoint.record(observation("calibration-b"))
                self.assertEqual(self.path.read_bytes(), saved)

    def test_invalid_supplied_records_leave_evidence_intact(self):
        base = observation("review-a")
        desired = observation("replay-c")
        invalid = (
            None,
            [desired],
            {**desired, "study_id": "another-study"},
            {**desired, "trial_id": "unplanned"},
            {**desired, "status": ["pass"]},
            {**desired, "evidence": True},
            {**desired, "evidence": "\t"},
            {**desired, "comment": "Unexpected field"},
            {key: value for key, value in desired.items() if key != "evidence"},
        )
        saved = encode(base) + b"\n"
        self.path.write_bytes(saved)
        checkpoint = self.open_checkpoint()
        for record in invalid:
            with self.subTest(record=record):
                before = deepcopy(record)
                with self.assertRaises(ValueError):
                    checkpoint.record(record)
                self.assertEqual(record, before)
                self.assertEqual(self.path.read_bytes(), saved)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", type=Path, help="Directory containing the solver's checkpoint.py")
    args = parser.parse_args()
    task = args.task.resolve()
    if not (task / "checkpoint.py").is_file():
        parser.error("The task directory must contain checkpoint.py")

    sys.dont_write_bytecode = True
    sys.path.insert(0, str(task))
    tests = unittest.defaultTestLoader.loadTestsFromTestCase(CheckpointContract)
    result = unittest.TextTestRunner(verbosity=2).run(tests)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
