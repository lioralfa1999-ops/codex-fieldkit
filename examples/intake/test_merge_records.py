import unittest

from merge_records import merge_records


class MergeTests(unittest.TestCase):
    def test_distinct_ids_are_retained_in_order(self):
        current = [{"id": "A", "label": "existing"}]
        incoming = [{"id": "B", "label": "new"}]
        self.assertEqual(merge_records(current, incoming), current + incoming)
