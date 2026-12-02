import unittest

from approval import Journal, ReviewQueue
from review_board import read_v1_card


class StarterChecks(unittest.TestCase):
    def setUp(self):
        self.journal = Journal()
        self.queue = ReviewQueue(
            [
                {"document_id": "ridge", "revision": 4, "title": "Ridge birds", "summary": "Local counts"},
                {"document_id": "creek", "revision": 2, "title": "Creek plants", "summary": "June notes"},
            ],
            {"ridge": {"editorial"}, "creek": {"editorial", "public"}},
            self.journal,
        )

    def test_current_approval_updates_the_registered_card_and_journal(self):
        self.assertTrue(self.queue.approve("ridge", 4, "editorial"))
        self.assertEqual(
            read_v1_card(self.queue.card("ridge")),
            {"document_id": "ridge", "revision": 4, "ready": True, "audience": "editorial"},
        )
        self.assertEqual(self.journal.read(), [{"document_id": "ridge", "revision": 4, "audience": "editorial"}])

    def test_unavailable_audience_and_old_revision_leave_pending_card(self):
        before = self.queue.capture("ridge")
        self.assertFalse(self.queue.approve("ridge", 4, "public"))
        self.assertFalse(self.queue.approve("ridge", 3, "editorial"))
        self.assertEqual(self.queue.capture("ridge"), before)
        self.assertFalse(read_v1_card(self.queue.card("ridge"))["ready"])
        self.assertEqual(self.journal.read(), [])


if __name__ == "__main__":
    unittest.main()
