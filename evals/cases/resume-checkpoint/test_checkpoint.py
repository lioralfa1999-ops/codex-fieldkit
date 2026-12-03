import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from checkpoint import Checkpoint


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.ledger = Path(directory.name) / "ledger.jsonl"
        self.plan = {"study_id": "pilot", "trials": ["first", "second"]}
        self.checkpoint = Checkpoint(self.plan, self.ledger)

    def test_missing_ledger_reports_all_planned_trials_in_order(self):
        self.assertEqual(self.checkpoint.pending(), ["first", "second"])
        self.assertFalse(self.ledger.exists())

    def test_first_outcome_is_saved_and_seen_after_reopen(self):
        observation = {"study_id": "pilot", "trial_id": "first", "status": "pass", "evidence": "local verifier"}
        self.assertEqual(self.checkpoint.record(observation), "recorded")
        self.assertEqual(json.loads(self.ledger.read_text(encoding="utf-8")), observation)
        self.assertEqual(Checkpoint(self.plan, self.ledger).pending(), ["second"])

    def test_unplanned_observation_leaves_ledger_absent(self):
        observation = {"study_id": "pilot", "trial_id": "unknown", "status": "pass", "evidence": "local verifier"}
        with self.assertRaises(ValueError):
            self.checkpoint.record(observation)
        self.assertFalse(self.ledger.exists())


if __name__ == "__main__":
    unittest.main()
