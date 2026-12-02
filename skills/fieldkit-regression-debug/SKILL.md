---
name: fieldkit-regression-debug
description: Diagnose, fix, and verify an unintended behavior change or a failing test with a known or suspected prior working state. Use when there is a concrete symptom and a workflow to reproduce it. Feature planning and broad project audits use their own workflows.
---

# Regression Debug

Extract a reliable failure signal, use it to identify the responsible behavior, and verify the correction through the path that regressed.

## Establish a failure signal

Use the user's observations, existing reports, and available logs and fixtures before asking for more. Ask only for a missing fact that would change the reproduction or expected result, such as the last working version, the triggering input, or whether the symptom appears after reload. Continue independent checks under stated low-risk, reversible assumptions. Use the answer as a reproduction condition or a final-state assertion.

1. Name the normal entry point, expected behavior, actual observation, revision, and environment. Check whether the expectation comes from a requirement, fixture, known-good run, or recollection.
2. Reproduce locally with the smallest input that still passes through the failing boundary. Keep the original reproduction available until the narrow case shows the same symptom.
3. Capture one decisive observation, such as the selected item, returned error, persisted value after reload, or specific event order. Debug output should help distinguish hypotheses and should omit sensitive values.
4. Compare failing and known-good behavior under matching inputs and configuration when possible. Use a separate checkout or other isolated copy if switching revisions would touch current work.

For intermittent failures, control the variable that matters. Replace delays with a deterministic barrier, freeze a relevant clock, or inject completion of one request after another. Log the trigger and the final observable state. If the race remains nondeterministic, record the number of attempts and the conditions of both outcomes.

## Isolate the cause

- Trace the failing observation back to the earliest boundary where actual and expected values diverge. Inspect data, state, or event order at that boundary before editing code.
- Check the relevant differences between comparisons, including generated artifacts, dependency versions, environment, seed data, and stale build output. Change one variable at a time where isolation matters.
- When a green check disagrees with a failing user path, resolve the path loaded by each process and compare collected cases. If a generated snapshot and live source diverge, reproduce and fix through the entry point users actually reach. Treat regeneration as a distinct step if the published artifact also needs updating.
- Use history or a bounded bisect when a repeatable signal exists, and keep a record of revisions with incompatible fixtures or build failures. Treat the first bad revision as a lead until the mechanism is demonstrated.
- Prefer a targeted experiment that distinguishes two plausible causes. Hold the first selection's response, complete the second selection, then release the first response and inspect which selection the normal view renders.

### When the problem appears after reload

Observe the value at the write boundary, re-open the item through a fresh process or browser context where practical, and compare the reloaded state. This distinguishes overwritten data from a stale read or a display issue. A current screen may still be showing optimistic state after a rejected write.

When diagnostic changes influence timing or behavior, repeat the reproduction without them. Keep the test independent of temporary logging and artificial UI state.

## Fix and establish coverage

When a fix is authorized, correct the earliest responsible code path within scope. Preserve callers that use the current interface and keep diagnostic changes only if they add product value. For review-only work, run permitted diagnostics and report the evidence and proposed correction.

Design a regression check around the externally observable failure. Where feasible, show the check failing against pre-fix behavior and passing after the correction. Use a fresh fixture or reset process state when comparing runs.

Also exercise the closest neighboring path that could be broken by the fix. For example, when rejecting stale responses, verify that the current request still updates state and that cancellation or error recovery retains its expected semantics. Expand coverage when a shared boundary or a risky side effect warrants it.

If verification fails, follow the remaining symptom and correct in-scope causes before rerunning the checks. If a required input, environment, or permission blocks reproduction or verification, finish independent checks and record the failure signal and what would unblock the original path. A targeted guard or trace may help when authorized. Keep the diagnosis provisional until a check demonstrates the original symptom and correction.

### Check the failure condition

When a new test passes immediately against the pre-fix revision, revisit the reproduction. A test that bypasses the normal entry point or asserts before an asynchronous completion can miss the regression. Add the necessary input, completion barrier, or final-state assertion. If the pre-fix run cannot be made compatible with the new test, record the independent failing observation you used.

## Report the result

- Identify the reproduced behavior, the responsible boundary or current hypothesis, and the revision or environment used.
- State what changed, which check exercised the original failure, and what the neighboring checks covered.
- Give exact outcomes for attempted checks. For an unresolved intermittent case, include the observed failure count and the conditions under which it occurred.
