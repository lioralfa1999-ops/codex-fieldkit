---
name: fieldkit-release-check
description: Assess release readiness, carry out authorized rollout steps, and verify the expected revision and user-facing behavior in the target environment. Use for ship decisions, staging or production checks, rollback preparation, or deciding whether a rollout succeeded.
---

# Release Check

## Identify the release and the request

Determine whether the user wants a readiness review, a rollout, post-release verification, or recovery. Identify the artifact or revision, target environment, affected workflows, acceptance checks, and the operation already authorized. Continue read-only preparation within existing access. Apply target changes only in the scope of the user's request and applicable rules.

Use configuration or target evidence to identify the environment. A branch name or familiar hostname alone can be ambiguous across accounts or regions.

Use release records, configuration, and earlier answers before asking about an unresolved decision that would change the target, acceptance check, or recovery. Ask “Which staging cohort should serve this build?” or “What must the downloaded report contain for the smoke check to pass?” Continue authorized checks that have known prerequisites. State a reversible assumption for a low-risk local check and confirm any unresolved target or recovery decision before acting on it. Apply the answer to the release plan and verify the agreed outcome.

## Prepare a reversible rollout

1. Inspect the current target state and the proposed artifact. Use an immutable identity where available, such as a commit, digest, build ID, or release ID. Record the previously deployed identity when reversing a change could be necessary.
2. Run the checks the project requires for the affected path. Match the artifact tested to the artifact intended for release. Inspect dependency, configuration, migration, and integration impacts when the diff touches them.
3. Identify a realistic recovery path and its limits. Keep application and data reversibility distinct. For a migration or another stateful change, verify compatibility with older application code and identify which steps can be rolled back safely. Record any required backup or forward recovery before a risky change.
4. Choose smoke checks and stop signals tied to the changed behavior. Record the expected observable result for the main action and any dependency that could fail independently.

During mixed-version rollout, verify compatibility of the active writer and installed readers, plus recovery from an interrupted transition. Treat migration completion and verified consumer drain as separate gates before changing the default format. Confirm the data state and consumers reached by the release in the target cohort.

For a review, stop at the readiness decision and evidence. For an authorized rollout, use the project's existing release mechanism. Record its release ID, operation result, and target.

## Verify the target

- Confirm the target serves the expected revision or artifact. Use a deployment record, version endpoint, runtime label, or another trusted signal. If a cache, region, or rollout split can show mixed revisions, check the affected route or cohort.
- Exercise a shared dependency and the user-facing workflow that the change could break. Verify content or state after the action, such as persistence after reload or the expected data in a generated file.
- Use read-only observations or approved smoke data in a live environment. Confirm any approved cleanup and keep production evidence free of sensitive values.
- If a deployment command returns an uncertain result, inspect current state and the operation record before retrying. A retry is appropriate when the prior request safely failed or the operation is idempotent.

Collect identity and behavior evidence for the same route or rollout cohort. Use a health response as evidence of reachability and exercise the actual feature for its acceptance check.

Bind consequential check results to the tested artifact identity and independent checker version. Before reusing evidence, confirm that the artifact bytes, input, and applicable gate match. A different artifact or a conflicting checker result requires a new check.

If a report shows a healthy route or passing run for a different build, configuration, or cohort, keep that observation scoped to the recorded target. If a completion acknowledgment is missing, reconcile the operation ID and current target revision before deciding whether to retry. A timeout by itself leaves the operation outcome open.

For an uncertain publish result, consult the destination's committed record using the same logical operation identity and expected content. A matching commit can be reconciled locally. An absent commit can be retried under the existing operation identity when authorized. A conflicting receipt or unreadable destination leaves the outcome unresolved. Preserve pending state until the committed result is established.

## Handle a failure within scope

Preserve the failing check and target evidence. Stop advancing the rollout when a release gate fails. Apply the planned recovery only when it is authorized and compatible with the actual state. Verify the recovered revision and important behavior using the same target checks.

A verified failure of a required condition blocks promotion even if another required check is still pending. Report the failure and the missing check separately. If no failure is established and required evidence is missing or invalid, keep the decision pending. A pass from another repetition, artifact, or target leaves the earlier failure open until the relevant criterion is verified again under the agreed policy.

When a tooling, configuration, or application defect blocks release and a fix is authorized, diagnose the cause, make the smallest effective correction, and rerun the failed gate and affected checks. Resume an authorized rollout after those checks pass, then verify the served revision and workflow again.

If release tooling or target access is unavailable, finish the local checks, document the identified artifact and recovery path, and name the target observation still needed. If an action is pending, state the exact environment, operation, and consequence.

## Report and stop

Track each relevant stage independently.

| Stage | Evidence |
| --- | --- |
| Readiness | Revision, local or CI checks, and known risks. |
| Artifact | Build or package identity and relation to the tested code. |
| Rollout | Release operation result and target. |
| Target verification | Served revision plus observed behavior on the target. |
| Recovery | Recovered revision and repeated target checks. |

Finish when the requested stage meets its checks, an authorized recovery is verified, or an identified prerequisite blocks further execution. Give the user the revision, environment, checks, and status for each stage reached.
