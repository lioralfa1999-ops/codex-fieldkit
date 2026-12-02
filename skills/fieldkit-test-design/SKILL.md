---
name: fieldkit-test-design
description: Design, add, or review deterministic tests for a specified behavior, known defect, or changed contract. Use when asked for test coverage, a regression test, a test plan, or help diagnosing a flaky test.
---

# Test Design

Use the smallest test that exercises the behavior through an entry point its callers actually use. Make each assertion useful for diagnosing a failure.

## Find the contract

1. Read the requested behavior, the affected entry point, adjacent tests, and the applicable test commands. For a defect, collect the triggering input, initial state, and observable symptom.
2. Identify which outcomes are stable promises and which details are implementation choices. Include existing inputs and persisted data when callers depend on them.
3. Choose a test boundary based on the failure. Use a unit test for a local contract, an integration test for behavior between components, and an end-to-end test for a dependency on the full user path.
4. Record any disputed expectation as an open decision. Test the expectations that are already established while that decision remains open.

Consider boundary values, ordinary success, meaningful failures, and state transitions. Include an adjacent case when the fix can affect it. Collapse cases that would detect the same fault with the same evidence.

## Resolve a disputed outcome

Use the user’s examples, existing tests, and supported behavior to settle expectations first. If two plausible outcomes would produce different fixes or assertions, ask the one question that distinguishes them. For example, “When saving fails, should the draft stay editable for a retry or revert to the last saved version?” If an environment difference matters, ask which supported platform must reproduce the failure.

While waiting, prepare the fixture and check the agreed behavior. Turn the answer into an expected state or test condition, then verify it through the entry point the user specified.

## Control what varies

| Source of variation | Test control |
| --- | --- |
| Time and expiry | Inject a clock or use framework timers and advance to the boundary explicitly. |
| Concurrent or asynchronous work | Drive order with barriers, manual promises, or observable readiness. Settle operations in both relevant orders and assert final state. |
| Randomness | Supply a fixed seed and retain the seed when a randomized case fails. |
| Files, databases, and process state | Start with a per-test fixture or namespace. Restore environment and dispose of resources even when an assertion fails. |
| Remote services | Use a fixture or test double at the integration boundary. Use an approved test environment if the remote contract itself is the behavior under test. |
| Platform settings | Set time zone, locale, viewport, or device identity explicitly when the behavior depends on it. |

Prefer observable completion signals and bounded test execution. For a timing-sensitive failure, force the event order locally and keep timeouts for diagnosing a test that stopped making progress.

For a guarded write with overlapping actors, use a barrier at the commit boundary and issue the competing request. Verify that the older write aborts without changing state if the newer operation takes effect first. A serialized implementation may complete the write first while the competing operation waits. Verify the ordered, committed outcomes after both finish.

## Make failure meaningful

- Arrange only the fields and dependencies needed to express the case. Name the scenario after the behavior and outcome.
- Assert the caller-visible result, the persisted state, or the relevant side effect. For failures, also check what the caller can observe or recover from.
- Reuse framework assertions and shared fixtures that already express the contract. Keep setup near the case when sharing it would hide important conditions.
- For a regression, verify that the old behavior fails the new check and that the fix makes it pass whenever a clean before-and-after run is available. Confirm the initial failure matches the defect and capture its assertion output.
- For potentially ambiguous writes, test failure before commit and after commit before acknowledgment. Reopen through the normal entry point, reconcile against the destination, and check visible content and materialization count across retries. Preserve the old pending input case when resumable state formats have changed.
- When a passing suite conflicts with a known failure, inspect test collection, skipped cases, imported source or build revision, and the command used by affected callers. Re-run the reproducer and the new case against the intended code. An exit code of zero with no relevant case executed leaves the regression unverified.
- For a flaky test, repeat the focused case under the suspected condition and record the repeat count and outcome. Where parallelism matters, also run it with the suite settings that produced the failure.

## Choose an assertion shape

Use a small table of named examples when the same rule applies to several inputs and independent failures stay easy to read. Use an invariant when many inputs vary but a single relationship always holds, such as preserving all records during a round trip. Use a scenario test for a sequence whose intermediate states affect the result.

For stored or exported data, load or parse the produced value through the relevant interface and compare the fields covered by the contract. For a public interface that intentionally returns configurable results, assert the required fields and relationships so optional fields can evolve.

## Verify and report

When a check fails, read its first relevant assertion or setup error. Determine whether the failure comes from product behavior, fixture setup, or an expectation that conflicts with the agreed contract. Correct the in-scope cause and rerun the same case. When the task includes fixing a product defect, patch the affected path and verify both the regression and the nearby behavior it must preserve.

Run the focused test first, then the closest existing suite that covers affected callers. Use broader suites when the change crosses their boundaries or project instructions require them. If a dependency blocks execution, keep the test or plan reviewable and give the exact command and missing prerequisite.

Report the behavior covered, test files, commands, and observed outcomes. Mark an unexecuted case as pending. If the request is for a plan, provide inputs, expected observations, test seams, and the proposed run commands.
