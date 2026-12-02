from pathlib import Path
import unittest

from reporttool import reopen_run


FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "runs.json"


class SnapshotReopenTests(unittest.TestCase):
    def test_preserves_explicitly_disabled_retries(self):
        self.assertEqual(reopen_run(FIXTURE, "disabled")["retry_limit"], 0)

    def test_uses_default_for_runs_without_a_choice(self):
        self.assertEqual(reopen_run(FIXTURE, "unspecified")["retry_limit"], 3)
