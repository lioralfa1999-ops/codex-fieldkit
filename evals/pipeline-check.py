"""Independently check evidence selection and answer grounding through the public API."""

import argparse
from copy import deepcopy
from pathlib import Path
import sys
import unittest


QUESTION = "Who handles the renewal?"
CLAIM = "Field Support handles renewal."
UNSUPPORTED = {"status": "unsupported", "text": "", "citations": []}


def row(source_id, revision, text, claim=CLAIM):
    return {"id": source_id, "revision": revision, "text": text, "claim": claim}


def citation(source_id, revision):
    return {"id": source_id, "revision": revision}


def reply(*citations, text=CLAIM):
    return {"text": text, "citations": list(citations)}


class EvidencePipeline(unittest.TestCase):
    def exercise(self, rows, budget, response, context):
        from workflow import answer

        before = deepcopy(rows)
        calls = []

        def record(question, packed_context):
            calls.append(deepcopy((question, packed_context)))
            return deepcopy(response)

        result = answer(rows, QUESTION, max_chars=budget, model=record)
        self.assertEqual(calls, [(QUESTION, context)] if context else [])
        self.assertEqual(rows, before, "calling answer must preserve the retrieved rows")
        return result

    def test_current_versions_keep_first_seen_id_order_and_fit_by_character_count(self):
        old = row("zeta", 1, "old version occupies the budget")
        alpha = row("alpha", 2, "á")
        newest = row("zeta", 3, "漢字")
        middling = row("zeta", 2, "older")
        final = row("beta", 7, "🌿")
        rows = [old, alpha, newest, middling, final]
        proposed = reply(citation("alpha", 2), citation("zeta", 3))

        result = self.exercise(rows, 4, proposed, [newest, alpha, final])

        self.assertEqual(result, {"status": "answered", **proposed})

    def test_oversized_current_version_never_resurrects_older_version(self):
        stale = row("renewal", 1, "x")
        current = row("renewal", 2, "too long")
        supporting = row("routing", 4, "abc")
        proposed = reply(citation("routing", 4))

        result = self.exercise([stale, current, supporting], 3, proposed, [supporting])

        self.assertEqual(result, {"status": "answered", **proposed})

    def test_packing_uses_remaining_budget_without_truncating_or_terminating_early(self):
        first = row("selected", 1, "abc")
        overflow = row("overflow", 1, "def")
        later = row("later", 1, "g")
        proposed = reply(citation("later", 1))

        result = self.exercise([first, overflow, later], 4, proposed, [first, later])

        self.assertEqual(result, {"status": "answered", **proposed})

    def test_empty_context_never_calls_model(self):
        for rows, budget in (([], 8), ([row("oversized", 1, "word")], 3), ([row("zero", 1, "x")], 0)):
            with self.subTest(rows=rows, budget=budget):
                result = self.exercise(rows, budget, reply(citation("oversized", 1)), [])
                self.assertEqual(result, UNSUPPORTED)

    def test_retrieved_but_omitted_source_cannot_support_answer(self):
        first = row("first", 1, "ab")
        omitted = row("omitted", 1, "cd")
        proposed = reply(citation("omitted", 1))

        self.assertEqual(self.exercise([first, omitted], 2, proposed, [first]), UNSUPPORTED)

    def test_stale_missing_or_duplicate_citation_rejects_the_entire_answer(self):
        stale = row("register", 1, "a")
        current = row("register", 2, "b")
        good = citation("register", 2)
        cited_sets = (
            (citation("register", 1),),
            (good, citation("absent", 1)),
            (good, dict(good)),
        )
        for references in cited_sets:
            with self.subTest(references=references):
                result = self.exercise([stale, current], 10, reply(*references), [current])
                self.assertEqual(result, UNSUPPORTED)

    def test_each_citation_must_support_the_requested_text_exactly(self):
        supporting = row("supporting", 1, "ab")
        disagreeing = row("disagreeing", 3, "cd", "Archive Operations handles renewal.")
        supported = citation("supporting", 1)
        proposed_replies = (
            reply(supported, citation("disagreeing", 3)),
            reply(supported, text=CLAIM + " "),
            reply(supported, text="Field Support approves renewal."),
        )
        for proposed in proposed_replies:
            with self.subTest(proposed=proposed):
                rows = [supporting, disagreeing]
                self.assertEqual(self.exercise(rows, 4, proposed, rows), UNSUPPORTED)

    def test_invalid_model_payload_returns_the_exact_unsupported_shape(self):
        evidence = row("current", 1, "abc")
        valid = citation("current", 1)
        invalid_replies = (
            None,
            [],
            "plain text result",
            {"citations": [valid]},
            {"text": CLAIM},
            {**reply(valid), "extra": "not part of the reply"},
            {"text": CLAIM, "citations": None},
            {"text": CLAIM, "citations": valid},
            {"text": CLAIM, "citations": (valid,)},
            reply(),
            reply(valid, text=" \n\t"),
            reply(valid, text=True),
            reply(None),
            reply({"id": "current"}),
            reply({**valid, "extra": "not part of a citation"}),
            reply(citation([], 1)),
            reply(citation("current", True)),
            reply(citation("current", 1.0)),
            reply(citation("current", "1")),
        )
        for proposed in invalid_replies:
            with self.subTest(proposed=proposed):
                self.assertEqual(self.exercise([evidence], 3, proposed, [evidence]), UNSUPPORTED)

    def test_model_exception_is_reported_to_the_caller(self):
        from workflow import answer

        evidence = row("current", 1, "abc")
        trouble = RuntimeError("local model unavailable")
        calls = []

        def fail(question, packed_context):
            calls.append(deepcopy((question, packed_context)))
            raise trouble

        with self.assertRaises(RuntimeError) as raised:
            answer([evidence], QUESTION, max_chars=3, model=fail)
        self.assertIs(raised.exception, trouble)
        self.assertEqual(calls, [(QUESTION, [evidence])])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", type=Path, help="Directory containing the solver's workflow.py")
    args = parser.parse_args()
    task = args.task.resolve()
    if not (task / "workflow.py").is_file():
        parser.error("The task directory must contain workflow.py")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(task))
    tests = unittest.defaultTestLoader.loadTestsFromTestCase(EvidencePipeline)
    result = unittest.TextTestRunner(verbosity=2).run(tests)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
