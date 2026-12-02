import unittest

from records import normalize


class RecordsTests(unittest.TestCase):
    def test_existing_version_two_record_reads_back(self):
        record = {"version": 2, "retry_limit": 2, "labels": ["demo"]}
        self.assertEqual(normalize(record), record)

    def test_missing_legacy_value_uses_default(self):
        self.assertEqual(normalize({"version": 1})["retry_limit"], 3)
