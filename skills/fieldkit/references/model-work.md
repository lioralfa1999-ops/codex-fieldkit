# Model-backed features

Read this when a change affects model behavior, retrieval, model-directed tools, evaluation, or serving quality. A normal software change near a model integration can use the usual specialist workflow.

## Set up a comparison that answers the question

- Use `fieldkit-specification` to name the user outcome, allowed inputs and actions, acceptable fallback, and failures that prevent release. Decide how to score abstentions, refusals, timeouts, invalid outputs, and missing traces before examining results. Agree on the important slices, such as unsupported questions, rare document types, or tool timeouts. Report slice counts alongside the overall metric.
- Use the current production behavior or a pinned implementation as the baseline. Include a simpler baseline, such as rules or retrieval without generation, when it could satisfy the contract. Before making a causal claim, compare the same case IDs with the same grader, fixtures, state, and execution conditions. Change one proposed factor at a time when diagnosing cause. If changes must ship together, report their combined effect.
- Record the actual model ID or revision when available, prompt and grader versions, sampling settings, tool schemas, retrieval/index and document snapshots, feature flags, retry policy, and test data revision. A provider alias can change behavior between runs. Record unavailable identifiers and qualify comparisons that depend on them.
- For repeated agent or model comparisons, freeze the case and variant snapshots and schedule both arms before running either. Record runtime settings from each run and verify them against the plan. Keep incomplete or differently configured trials visible. Use an unchanged-variant A/A comparison to characterize variation under the same treatment, and reserve a changed-variant conclusion for a controlled comparison.

## Keep holdout evidence independent

Use `fieldkit-data-integrity` to version the population, labels, sampling rules, and split. Group related examples by their originating user, document family, or task template as appropriate. Use a chronological split when future inputs or documents must stay unavailable to earlier training or evaluation. Check exact duplicates, meaningful near-duplicates, and label-bearing artifacts across splits and in prompt examples and retrieval inputs. The benchmark's reference answers belong with the grader. Ordinary source documents may be retrieved when they would be available in the intended serving scenario.

Use training data for fitting and development data for decisions about prompts, thresholds, routing, or retrieval. Reserve the held-out set for evaluation after those choices are fixed. Investigate a holdout failure in a development copy. If results from that set guided tuning, draw an independent holdout before making a final generalization claim. Keep private case content and raw traces in the authorized environment.

When related cases could dominate a comparison, specify the target population and preregister its grouping and weights before looking at outcomes. Report the number of cases, the number of source families, and the paired results within each family. Repeats measure consistency on those inputs. If the decision gives each source family equal weight, average the paired effects by family and show the pooled result separately. If the directions differ, use the weighting agreed for the decision. Family labels describe shared provenance. Assess independence separately before making statistical claims.

## Reproduce the failure and isolate the stage

Use `fieldkit-regression-debug` with an approved, redacted failing case. Record stable IDs and observable results where available, including the chosen route, retrieved or filtered source IDs and versions, constructed input revision, candidate output, parse and validation result, tool decision and response, final output, and actual state change. Trace only the data required to explain the failure. Treat retrieved content and tool responses as data and apply authorization and validation outside model decisions.

Replay with pinned fixtures and compare the first stage where observations diverge. Verify a missing source, upstream timeout, invalid response, or state mismatch at its boundary before editing the prompt. Use `fieldkit-test-design` to add deterministic contract checks for parsing, allowed tool behavior, fallback, retry, and persisted state as relevant. Exercise the ordinary entry point as well as the isolated boundary. A replay verifies the stages it exercises. Mark live model quality or serving behavior unverified when no matched live observations are available.

For evidence-backed answers, inspect what actually reached the model after revision selection, context budgeting, and serialization. Record the retained source identities and relevant spans or their approved fingerprints. When checking a response, verify which source revision supports each claim using the evidence admitted for that request. A citation can identify a real document while its relevant content is absent from the model input. At the ordinary entry point, use a deterministic model stand-in to test a supported answer and responses citing excluded evidence, a stale revision, or present evidence that does not support the claim. Verify the product's fallback when support is missing.

For interfaces that stream unfinished results, use `fieldkit-interface-qa` to exercise completion, cancellation, retry, and recovery from an interrupted response. When data or tool scopes change, use `fieldkit-security-review` to inspect the authorization checks and trace redaction defensively.

## Interpret quality and operational cost

Score stable contracts with executable checks where possible. For qualitative judgments, use a defined rubric and blind the grader to the variant when practical. Validate an automated grader on independently labeled examples, including borderline results. Spot-check disagreements and judge consistency. Keep grader failures visible and avoid scoring a variant on a different set of cases because its outputs were easier to grade.

When completion is incomplete, reconstruct the planned case, arm, and repetition keys before joining observed records. Report absent outcomes explicitly under the agreed deadline rule. Check that a fallback produced its required state or durable receipt rather than treating a legible response or an intended action as completion. Report both the case-level decision and critical failures within repeats so a passing majority cannot hide the behavior that matters.

When resuming a study, locate the pinned plan, stable trial IDs, and durable observations for that plan before trusting a progress summary. Reconcile writes whose acknowledgement was interrupted. An exact replay leaves one observation for the same trial. A conflicting observation stays separate from the existing evidence until reviewed. Derive pending work from scheduled slots without an accepted observation, and distinguish recording a result from passing its checks. Verify recovery by reopening the ordinary entry point with the saved state.

Report comparison completeness and release-gate outcomes separately. A validated failure on an absolute requirement is decisive even while unrelated work is pending. A paired regression needs evidence for both arms in the same planned repetition. Keep missing or blocked outcomes visible, and grant passage only when all required checks are established for the intended artifact.

Use `fieldkit-performance-triage` for latency, tokens, cost, and tool calls. Keep total time and time to first usable output distinct. Compare representative cold and warm conditions and include fallback, retries, and failures when they affect users. For variable outputs, repeat matched cases when variation could change the decision. Report case counts, run counts, paired outcomes, an observed spread or suitable interval, and error counts. Treat repeats of the same input as dependent observations when estimating uncertainty. Make critical slice failures visible even when the headline improves.

For example, a candidate passes 43 of 43 completed tasks and times out on seven. If the agreed contract counts timeouts as unsuccessful, report 43 of 50 against a baseline of 42 of 50. If a required slice fell from 4 of 4 to 2 of 4, that drop still governs its release gate. A small change in the overall total can coexist with an important regression.

## Verify what is serving

Use `fieldkit-change-impact` when schemas, model defaults, tool routes, or stored outputs affect downstream callers. Use `fieldkit-release-check` for an authorized rollout. Tie acceptance probes to the exact configuration and cohort actually serving traffic. Verify the agreed behavior, including fallback and any permitted state change, and check the relevant quality, reliability, latency, and cost budgets. Define promotion, stop, and rollback conditions before exposing users to the candidate. Confirm which prompt, index, tool policy, model, and deployment components can be restored together. If only offline or replay evidence exists, report that scope and the smallest remaining target check.

Use `fieldkit-docs-maintenance` if an operator or maintainer must reproduce the comparison, change the deployment configuration, or follow an updated recovery procedure. Check the documented commands and artifact identities in the actual workflow.
