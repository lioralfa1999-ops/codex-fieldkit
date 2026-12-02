---
name: fieldkit-security-review
description: Perform a defensive static security review of in-scope source, diffs, configuration, or dependency changes. Use to identify trust-boundary and permission risks, prioritize fixes, or verify that protective controls are present in code.
---

# Defensive Security Review

Use local source inspection and approved defensive checks. Keep work within the supplied artifacts and the review scope. Describe protective changes and the evidence that supports them.

## Determine scope and baseline

1. Identify the change, comparison revision, affected components, and environments the evidence covers. Read applicable project instructions and understand the data and permissions the component handles.
2. For a diff review, inspect changed files and the callers, configuration, or tests needed to understand their effect. Label issues that predate the change when the baseline supports that conclusion.
3. Identify protected data, relevant roles, external dependencies, entry points, and trust boundaries. Follow inputs to the operations they can influence and review the controls that apply along the way.
4. Record assumptions and evidence gaps, especially when a control depends on deployment settings, feature flags, or upstream components.

## Confirm the intended boundary

Use available policy, tests, and configuration to identify the intended control first. When an unresolved choice changes what a fix should permit, ask about the specific boundary. “Which support roles may access this record, and within which account?” identifies the authorization rule. “Which deployed release or configuration owns this endpoint?” identifies the revision whose safeguards apply.

While waiting, continue static review of known boundaries and record the undecided case. Use the answer to specify a protective invariant and verify it with representative roles or approved configuration through a defensive check.

## Inspect relevant controls

| Surface | Review focus |
| --- | --- |
| Identity and authorization | Check the identity source, permission checks at the operation boundary, tenant scope, and fail-closed behavior. |
| Input and output | Check parsing, bounds, encoding, parameterized queries, and the handling of structured data at trust boundaries. |
| Secrets and private data | Check lifecycle, storage, logs, telemetry, export, and retention. Refer to paths and control behavior and redact sensitive values. |
| Files and external requests | Check allowed destinations, resource limits, ownership, safe defaults, and error handling. |
| State and concurrency | Check transactional invariants, retries, idempotency, and authorization that depends on mutable state. |
| Configuration and dependencies | Check effective defaults, scope of credentials, version locks, documented upgrade constraints, and known affected version ranges where applicable. |

Choose the surfaces relevant to the evidence. Escalate uncertainty about a boundary by finding the control’s definition, tests, or approved configuration. Keep validation to static inspection, existing defensive checks, or tests expressing the intended protective invariant. Keep review artifacts free of attack payloads, bypass instructions, and sensitive records.

For a model-assisted workflow, inspect the boundary where model or retrieved content becomes an application action. Confirm that the application independently validates the structured payload and enforces user authorization at that boundary. Use a harmless synthetic document for a defensive check of the expected behavior when content includes instruction-like language. Keep user or project authorization anchored to its actual source.

For approval workflows that restore or edit an object, separate recoverable content from the authorization for a particular revision, audience, or action. Verify the current state and current policy at the approval boundary. Confirm that the visible result and the required audit record remain consistent after success, rejection, and retry. Exercise the supported failure boundary with ordinary operations and synthetic data.

## Write actionable findings

For each finding, include a title, affected location and revision, risk severity, confidence, and the key evidence. Explain what condition is necessary for impact and what safeguard is missing or ineffective. Base severity on the affected assets, the reachable interface and permissions, and the scale of the potential impact.

Recommend the smallest sound control change and a way to verify the protective behavior. Cite specific code, configuration, tests, or authoritative advisories. Mark a possible finding as unverified when the evidence depends on an unresolved assumption.

## Handle dependency evidence

Compare the resolved version with the affected and fixed ranges from a maintainer or official advisory. Determine whether the dependency belongs to the deployable artifact, build tooling, or test setup. Record the use context and any condition that limits applicability.

For an upgrade or replacement, verify the resolved version and revisit the affected control or interface with the project’s supported tooling. Keep unknown deployment versions visible in the findings.

## Record the strength of the evidence

Distinguish a missing control visible directly in the review scope from a control whose definition is unavailable. Where a risk depends on multiple conditions, state which are visible in the artifacts and which require confirmation from the responsible owner.

## Verify and close

Where the task authorizes a fix, patch the defensive control at the operation boundary and review affected callers. Verify that the intended restrictions hold and that ordinary permitted operations still work, using local defensive checks or a focused test of the protective invariant. If a check fails, diagnose the in-scope cause and correct the control, test fixture, or configuration before rerunning. Record commands, outcomes, and environmental limits.

Order findings by risk. Report the reviewed revision and scope, evidence for each finding, fixes and checks performed, and areas that need further verification. When no findings are substantiated, state the coverage and resulting limits of the review.
