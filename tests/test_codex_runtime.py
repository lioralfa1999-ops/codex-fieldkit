import importlib.util
import json
from pathlib import Path
import unittest


SOURCE = Path(__file__).resolve().parents[1] / "evals" / "codex-runtime.py"
SPEC = importlib.util.spec_from_file_location("fieldkit_codex_runtime", SOURCE)
RUNTIME = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNTIME)


class CodexRuntimeTests(unittest.TestCase):
    def test_uses_launch_effort_and_limits_reads_to_requested_agents(self):
        calls = []

        def request(method, params):
            calls.append((method, params.copy()))
            if params["threadId"] == "parent":
                return {"thread": {"turns": [{"items": [
                    {"type": "subAgentActivity", "agentPath": "/root/a", "kind": "started",
                     "agentThreadId": "a-thread", "model": "config-alias", "reasoningEffort": "xhigh"},
                    {"type": "subAgentActivity", "agentPath": "/root/a", "kind": "completed",
                     "agentThreadId": "a-thread"},
                    {"type": "subAgentActivity", "agentPath": "/root/b", "kind": "started",
                     "agentThreadId": "unrelated-thread", "model": "another-alias", "reasoningEffort": "low"},
                ]}]}}
            if params["threadId"] != "a-thread":
                raise AssertionError("Unexpected thread read")
            return {"thread": {"model": "config-alias", "modelProvider": "local-provider",
                               "reasoningEffort": "ultra", "unrelated": "omitted data"}}

        record = RUNTIME.collect(request, "parent", ["/root/a"], "test-version")
        self.assertEqual(calls, [("thread/read", {"threadId": "parent", "includeTurns": True}),
                                 ("thread/read", {"threadId": "a-thread", "includeTurns": False})])
        self.assertEqual(record["/root/a"]["runtime"]["settings"]["reasoning_effort"], "xhigh")
        self.assertEqual(record["/root/a"]["saved_thread_config"]["reasoning_effort"], "ultra")
        self.assertTrue(record["/root/a"]["completion_recorded"])
        self.assertNotIn("a-thread", json.dumps(record))
        self.assertNotIn("omitted data", json.dumps(record))

    def test_rejects_ambiguous_or_unobserved_launches(self):
        for events in ([], [
            {"type": "subAgentActivity", "kind": "started", "agentPath": "/root/a",
             "agentThreadId": "first-id", "model": "alias", "reasoningEffort": "high"},
            {"type": "subAgentActivity", "kind": "started", "agentPath": "/root/a",
             "agentThreadId": "later-id", "model": "alias", "reasoningEffort": "xhigh"},
        ]):
            with self.subTest(count=len(events)):
                def request(method, params):
                    self.assertEqual(params["threadId"], "parent")
                    return {"thread": {"turns": [{"items": events}]}}

                with self.assertRaisesRegex(ValueError, "Expected one recorded launch"):
                    RUNTIME.collect(request, "parent", ["/root/a"], "test-version")


if __name__ == "__main__":
    unittest.main()
