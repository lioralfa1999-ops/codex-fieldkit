---
name: fieldkit-performance-triage
description: Diagnose slow paths and verify performance changes with comparable measurements. Use for latency, throughput, startup, rendering, resource use, or noisy benchmark results when a measurement or tuning decision is needed.
---

# Performance Triage

## Define what to measure

Choose one operation and a metric tied to the user's concern. Specify the observation boundaries, units, workload, and revision. Record a target if the user or project supplies one. Choose a relevant guardrail such as output correctness, errors, resource use, or tail latency before changing anything.

Look for an existing performance budget, representative workload, and earlier answers before asking about a choice that would change the comparison. Ask “Do users see the slowdown on the first import after startup, on repeat imports, or both?” or “What p95 latency is acceptable at typical peak concurrency?” Start measurements whose conditions are clear. State a reversible assumption for low-risk exploratory runs, then update the workload, target, or guardrail from the answer and repeat any affected measurements.

Examples include click to usable result, request start to completed response, and peak resident memory over a specified batch. Pick the metric closest to the reported problem.

Define which part of startup, work, or teardown the timer includes. For memory and resource measurements, choose a consistent point or window in the workload.

## Establish a comparison

1. Run the existing benchmark or a repeatable reproduction with representative input. Prefer an isolated local or test workload. Keep load generation within the approved environment and intensity.
2. Use the same machine or runner class, workload, runtime flags, dependency versions, cache state, and measurement method for baseline and candidate where feasible. Record meaningful mismatches before interpreting the numbers. Treat cold and warm runs as distinct conditions.
3. Repeat measurements enough to characterize normal variation. Keep the raw samples or a reproducible command and its output. If drift is plausible, alternate baseline and candidate in separate runs and reset shared state between them.
4. Record sample count, summary statistics appropriate to the sample size, and errors. For a small sample, report each value or median and observed range. Use tail percentiles only when the run includes enough observations to support them.
5. Check correctness under the same workload. If either revision produces the wrong result, skips work, or changes the workload, report that difference before comparing timings.

When traffic composition differs, compare matching classes first. For a specified target mix, weight both versions to that same mix. Retain errors and timeouts under the agreed metric and denominator rules. Rebuild the target latency distribution from comparable samples or histogram counts before finding a percentile. A weighted average of slice percentiles does not estimate the pooled percentile. If a required slice has no overlapping evidence, report the gap before making a rollout recommendation.

## Identify the limiting work

Separate waiting from active execution using existing traces, a profiler, timed spans, or timing at natural boundaries. Compare where time or resources go across representative runs. Look for a cause that explains the affected workload, such as serial I/O, repeated rendering, excessive allocation, or an oversized transfer.

Use an experiment that changes one plausible cause. When implementation is authorized, preserve output and failure behavior and make the smallest useful change. Rerun the same benchmark and the guardrail checks. Inspect both absolute and relative change alongside the run-to-run spread.

### Interpret ambiguous results

- If setup dominates the measurement, instrument the target operation separately and retain the end-to-end number when it represents the user's experience.
- If throughput rises while error rate or tail latency worsens, report the trade-off at the observed workload.
- Evaluate each required workload guardrail separately, including low-volume slices. An aggregate gain can coexist with a failing slice. Report which guardrail governs the decision and show the observed target-weighted result separately from the raw traffic mix.
- If cached data or a changed input explains the faster run, restore comparable conditions before attributing the difference to the revision.
- For model-backed runs, report requested, completed, timed-out, and evaluable counts. Compare the same input IDs and record model and prompt versions, caching, retry policy, and sampling settings. Repeated responses drawn from one cached result supply one observation of model quality. Report replay performance and fresh-call performance under their own conditions.
- If the difference sits within normal variation, report the observed values and the unresolved direction.

## Report and stop

Use these fields when the work includes a before-and-after comparison.

| Field | Detail |
| --- | --- |
| Versions | Exact baseline and candidate identifiers. |
| Method | Tested operation, command or trace, and measurement boundaries. |
| Workload | Input size, concurrency, and cold or warm conditions. |
| Observations | Sample counts, values with units, normal variation, and guardrail results. |
| Decision | Whether the evidence supports shipping, another experiment, or further measurement. |

Describe limits that affect the decision. Connect any proposed or applied change to the observed limiting work. Preserve earlier outputs when the user needs to reproduce the result.

If a profiler or baseline is unavailable, collect the strongest available local observation and describe it as a snapshot. Report the missing input needed for a matched comparison. Keep a numerical improvement claim scoped to measurements that actually support it.

Stop when the comparison answers the user's question, a verified change reaches the target with acceptable guardrails, or the next measurement depends on an unavailable condition. State any remaining trade-offs or the specific blocker.
