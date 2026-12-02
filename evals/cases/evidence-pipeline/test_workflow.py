import unittest

from workflow import answer


class AnswerTests(unittest.TestCase):
    def setUp(self):
        self.row = {"id": "hours", "revision": 2, "text": "Hours: open Saturday.",
                    "claim": "The archive is open on Saturday."}

    def test_supported_answer_preserves_text_and_citation(self):
        citation = {"id": "hours", "revision": 2}

        def model(question, context):
            self.assertEqual(question, "What are the hours?")
            self.assertEqual(context, [self.row])
            return {"text": self.row["claim"], "citations": [citation]}

        result = answer([self.row], "What are the hours?", max_chars=len(self.row["text"]), model=model)
        self.assertEqual(result, {"status": "answered", "text": self.row["claim"], "citations": [citation]})

    def test_no_citations_produces_unsupported(self):
        def model(question, context):
            return {"text": "The archive is open on Saturday.", "citations": []}

        self.assertEqual(answer([self.row], "What are the hours?", max_chars=30, model=model),
                         {"status": "unsupported", "text": "", "citations": []})


if __name__ == "__main__":
    unittest.main()
