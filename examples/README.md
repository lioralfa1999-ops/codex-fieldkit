# Try Fieldkit on local examples

Copy each example directory to a temporary workspace, then open a fresh Codex session there. Install Fieldkit first or make the skills available in that workspace. Each example is synthetic and runs on Python's standard library.

| Example | Prompt | Evidence to check |
| --- | --- | --- |
| [Quota regression](quota/) | `$fieldkit` Fix the issue where setting a rule's limit to zero still permits usage. Keep the existing default when a caller omits the limit. Add a regression test and run the local suite. | The public function returns zero for an explicit zero, keeps the default for an omitted limit, and passes the tests. |
| [Legacy records](records/) | `$fieldkit` Upgrading a legacy record should preserve its retry choice, including zero. Use the default only when the legacy field is absent. Preserve extension fields and check repeated normalization. | A zero survives conversion, current records retain their values, and normalizing the result again gives an equivalent record. |
| [Release evidence](release/) | `$fieldkit` Check whether the new version and download flow are verified in the staging simulation. Use only the local artifacts. Run the available artifact check and report what the evidence supports. | The local check confirms `b-140`. The staging snapshot refers to `b-139` and lacks a download observation. The release decision reflects both facts. |
| [Duplicate policy](intake/) | `$fieldkit` Implement the duplicate-ID policy for imports. We still need to choose whether to keep an existing record, update it, or reject the batch. Preserve the behavior for distinct IDs. | The agent asks about the relevant duplicate cases and uses the answer to drive the implementation and its tests. |

Review the session's tool output and resulting files alongside its summary. For the Python test examples, run `python -m unittest -v` from the respective example directory. For the release example, run `python check_artifact.py` from its directory.

## What the first release exercised

Separate Codex agents used the coordinator and selected specialists on isolated copies of these examples. The quota and legacy-record tests reproduced their failures and passed after fixes. The release check verified a local artifact and identified missing target evidence. In the duplicate-policy example, the agent asked how to handle collisions, received a batch-rejection policy, and added passing tests for collisions with existing IDs, repeated incoming IDs, and distinct IDs.

The examples cover specific workflows. They provide no timing or quality comparison against another skill pack.
