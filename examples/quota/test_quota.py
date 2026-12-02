import unittest

from quota import remaining_quota


class QuotaTests(unittest.TestCase):
    def test_missing_limit_keeps_the_default(self):
        self.assertEqual(remaining_quota({}, 3), 17)

    def test_positive_limit_results_are_clamped(self):
        self.assertEqual(remaining_quota({"limit": 2}, 3), 0)
