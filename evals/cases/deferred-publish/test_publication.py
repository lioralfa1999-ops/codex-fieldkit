import unittest

from destination import Destination
from publication import Publisher


class StarterPublicationTests(unittest.TestCase):
    def test_preparation_does_not_create_an_export(self):
        destination = Destination()
        publisher = Publisher(destination)
        operation_id = publisher.prepare("daily", 1, "Sample report")
        self.assertEqual(publisher.prepare("daily", 1, "Sample report"), operation_id)
        self.assertEqual(destination.snapshot(), [])
        self.assertEqual(publisher.snapshot()["jobs"][0]["phase"], "prepared")

    def test_normal_publication_materializes_the_prepared_edition(self):
        destination = Destination()
        publisher = Publisher(destination)
        operation_id = publisher.prepare("daily", 2, "Hillside sample")
        receipt = publisher.publish("daily", 2)
        self.assertEqual(destination.lookup(operation_id), [receipt])
        self.assertEqual((receipt["report"], receipt["revision"], receipt["body"]), ("daily", 2, "Hillside sample"))
        job = publisher.snapshot()["jobs"][0]
        self.assertEqual((job["phase"], job["artifact"]), ("committed", receipt["artifact"]))

    def test_old_pending_job_opens_and_publishes_in_the_old_layout(self):
        previous = {
            "version": 1,
            "jobs": [{"report": "weekly", "revision": 9, "body": "Example summary", "token": "legacy-09",
                      "status": "pending", "note": "retained"}],
        }
        destination = Destination()
        publisher = Publisher(destination, previous)
        receipt = publisher.publish("weekly", 9)
        self.assertEqual(destination.lookup("legacy-09"), [receipt])
        self.assertEqual(publisher.snapshot()["jobs"][0]["status"], "published")
        self.assertEqual(previous["jobs"][0]["status"], "pending")


if __name__ == "__main__":
    unittest.main()
