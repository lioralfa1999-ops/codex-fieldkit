import unittest

from predictions import ReviewQueue


class ReviewQueueTests(unittest.TestCase):
    def test_complete_reply_updates_requested_row_and_preserves_existing_note(self):
        queue = ReviewQueue(
            [
                {"id": "A", "revision": 1, "note": "Follow up tomorrow"},
                {"id": "B", "revision": 7, "note": "Waiting for customer"},
            ]
        )
        batch = queue.begin(["A"])

        self.assertTrue(queue.apply(batch, [{"id": "A", "category": "billing", "score": 0.7}]))
        self.assertEqual(queue.last_applied, batch.id)
        self.assertEqual(queue.rows["A"], {
            "id": "A", "revision": 2, "note": "Follow up tomorrow", "category": "billing", "score": 0.7,
        })
        self.assertEqual(queue.rows["B"], {"id": "B", "revision": 7, "note": "Waiting for customer"})


if __name__ == "__main__":
    unittest.main()
