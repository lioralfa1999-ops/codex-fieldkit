---
name: fieldkit-docs-maintenance
description: Update or review repository, API, setup, runbook, and user documentation against source code and verified behavior. Use for stale instructions, broken examples, changed commands or options, and documentation that must match a specific release or environment.
---

# Docs Maintenance

Keep the reader’s path from intent to result accurate for the supported version and environment. Preserve the author’s wording where it already describes the correct behavior.

## Establish the source of truth

1. Identify the target audience, task, version, supported platforms, and the documents the user asked to change. Find the entry page a reader is likely to start from.
2. Trace disputed statements to relevant code, command help, a schema, tests, or versioned upstream documentation. When code and released behavior differ, identify the version each statement describes.
3. Search for linked or repeated instructions using exact option names, paths, and terms. Keep the main explanation in a maintainable location and align affected entry points in scope.
4. Classify claims by what verifies them. A supported flag can come from CLI help, a deployment claim needs environment evidence, and a successful example should produce an observable result.

## Decide which reader and release to cover

Use the request, navigation, release tags, and contribution rules to infer the audience and publication target. Ask when the remaining choice changes the instructions or the verification environment. “Should this setup guide start from a fresh install or guide an upgrade from the current stable release?” gives the reader’s starting state. “Which release should the example run against?” selects the command and documentation version to check.

While waiting, trace existing instructions and fix confirmed errors in shared material within scope. Use the answer to choose the starting state, follow the edited instructions, and check that the intended reader reaches the expected result.

## Make the smallest useful correction

- Preserve the document’s voice, terminology, heading structure, and stable anchors. Update linked references when a changed heading must affect an anchor.
- Put required prerequisites before the steps that depend on them. State the expected starting directory, environment, permissions, and input shape where they affect success.
- Keep examples complete enough to run within their stated assumptions. Use synthetic identifiers and marked placeholders for account, machine, or credential values.
- Use the repository’s supported tooling and installation commands. Where platforms or versions require distinct steps, give the reader the condition that selects each path.
- Separate a procedure from its expected result. Include a brief recovery step for common failures when it follows from the source behavior.
- Place migration or compatibility information next to the affected step when the supported path depends on existing state.

## Verify reader-visible behavior

| Changed material | Verification |
| --- | --- |
| Commands or configuration | Run the safe path in an appropriate environment or inspect supported arguments, defaults, and paths. Record which you did. |
| Code example | Run it with representative inputs or use the project’s documentation example runner. Compare the result with the documented expectation. |
| API request or response | Check identifiers, methods, types, response fields, and error conditions against the matching schema or implementation. |
| Links and cross-references | Check relative destinations and anchors, and use the project’s link checker when available. |
| Published or generated output | Build the documentation or render the changed page when tooling is available. Inspect the changed content in its rendered context. |

Use safe examples and dry-run or local verification for procedures with side effects. When a live action is outside scope, verify the command interface and describe the documentation coverage accurately.

For a documented fixture or replay, start from the released artifact or clean checkout a reader will have. Run the exact command from its documented directory with the named fixture revision. Check a stable assertion such as selected evidence IDs or a validated output schema. Scope results to replay unless the claimed live behavior was separately observed.

When an example fails under its stated prerequisites, identify whether the mistake is in the command, prerequisites, example data, or underlying software. Fix the instructions or example and run the same reader path again. If the task covers a confirmed software defect, fix it in the appropriate component and verify the example against the corrected behavior. Otherwise document a verified supported path where one exists and report the defect separately.

## Keep generated docs in sync

Find the template, schema, or annotated source behind generated content. Use the project’s generation command if the contribution workflow tracks generated outputs. Inspect the resulting diff for the intended update and for accidental changes caused by tool version drift.

When docs are versioned, check the version selector or published navigation path. Apply corrections to older versions only when the same behavior and support policy apply to those versions.

## Handle conflicting evidence

When sources disagree, isolate the exact statement and compare the relevant revisions and environments. Use the verified behavior for the documentation’s target. If a missing runtime or release makes the answer uncertain, preserve the reader’s safe path and identify the statement that still needs verification.

## Finish the change

Read the edited path in reader order. Check that each step has the information required to run it and a way to tell whether it worked. Run the relevant formatter, checks, or build when available. Report the documents changed, the evidence used, and any examples that still require a specific environment.
