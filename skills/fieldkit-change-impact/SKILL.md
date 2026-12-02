---
name: fieldkit-change-impact
description: Trace the consumers and compatibility risks of a code change, then implement and verify the authorized change or review it. Use for shared interfaces, stored or serialized formats, behavior changes across modules, and migrations with uncertain reach. A localized edit with an obvious caller usually needs only its focused check.
---

# Change Impact

Determine which existing behaviors depend on the change, what those consumers need, and which checks will establish compatibility. Use the user's intended change and the current worktree as the starting point.

## Establish the comparison

Use the user's stated requirements, the diff, and existing compatibility evidence before asking for details. Ask only if a remaining decision changes the work or its verification, such as which external clients must keep working or which versions will coexist. Continue independent work under stated low-risk, reversible assumptions. Turn the answer into a consumer requirement and a check for that consumer.

1. Identify the requested behavior, the current behavior, and the comparison revision or artifact. When a diff contains unrelated work, map only the relevant hunks and preserve the rest.
2. Name each affected boundary in terms a consumer can observe. Examples include public exports, request or event types, configuration keys, CLI output, database columns, cache keys, and rendered actions.
3. Record the behavioral delta for each boundary. Check omitted fields versus explicit empty values, changed defaults, error codes, sorting, rounding, timeout or retry semantics, and response ordering when applicable.

## Find consumers that matter

- Start at the changed boundary and follow registration and dispatch paths outward. A handler may be reachable through a re-export, plugin manifest, configuration string, feature flag, generated client, queue binding, or test fixture.
- Search for the old and new names and the serialized spelling. Search a stable literal from the wire format when imports reveal little. Check the module's generating source and regeneration command before treating checked-in generated files as authoritative.
- Confirm that apparent references participate in a reachable path. For external consumers, a supported version, contract fixture, or interface document can show an obligation even when the consuming code is unavailable.
- Follow to the next boundary only when the upstream change can affect it. Stop a chain where the next layer demonstrably normalizes the difference, and record the normalizing behavior.
- For a rolling change, check both version directions that can coexist. Compare old readers with new writers and new readers with previously persisted data. Include replay, background work, or cached responses when their lifetime crosses the rollout.
- During coexistence, constrain accepted writes to the meaningful value range shared by the required readers. Check the exact wire form through the installed reader even when the field name stays the same. Exercise rejections at compatibility limits and confirm that rejected writes leave stored state and revisions intact.
- When runtime settings affect outputs, map them as inputs to the contract. Check model or template versions, retrieval snapshots, feature flags, schema versions, and tool policy where relevant. Follow an actual cached or persisted result through dispatch and verify that an output-changing input separates or invalidates stale entries.
- For rollback or restore, distinguish fields copied from historical content from current metadata recalculated by the writer. Through the registered consumer, verify omitted, empty, and null field behavior when supported. Compare the whole public result and retained source data for both a successful transition and a rejected one.

## Turn the map into checks

For each consequential boundary, capture the evidence and a check at the ordinary entry point. A small change can fit in a few lines. Use a table when several consumers or versions need independent coverage.

| Boundary | Consumer and evidence | Expected behavior | Focused check |
| --- | --- | --- | --- |
| Pagination token | Older saved links contain the former token shape | Supported links open the same page after the change | Replay one prior-format token through the public route |

Choose a check that fails on the compatibility break you identified. For an ordering contract, give it competing values and assert the exact relevant outcome. For a default, omit the option and assert through the consumer. A type check can cover the shape while a behavioral check covers the semantics.

For an authorized change, capture the baseline and reproduce any observed compatibility break through the affected boundary. Implement the requested change and rerun the focused checks through the ordinary entry points. If a check fails, isolate and fix in-scope causes, then rerun it. For review-only work, run permitted checks and report the evidence. If a required consumer or artifact remains unavailable, finish independent checks and state which compatibility claim remains open.

### Follow one change through the map

A command returns a JSON amount as minor units. A requested switch to decimal units can affect exported JSON, cached results, and scripts even if they all continue accepting a number. Find the formatter and the command's actual output path, then look for code or docs that establish the unit. A fixture with a nonzero fractional amount can detect silent rescaling.

If a renderer already normalizes that output to display units, verify that it receives the right source value before closing that branch of the map. A file supplied to integrations remains an affected boundary when the renderer masks the change.

### Resolve meaningful unknowns

Start with checks that would change the implementation decision. If there is no evidence of whether an older reader accepts a new optional field, replay a new fixture through that reader before changing the writer. If the reader is unavailable, retain the versioning constraint in the report so the implementation can preserve the supported format or explicitly negotiate the change.

## Report coverage

- State the comparison point and the changed behavior.
- Give the affected consumers, the evidence linking each material consumer to the change, and the checks executed with their outcomes.
- Record runtime, generated, or external consumers whose behavior could not be established. Mark the unknown and explain what would resolve it.
- Highlight the smallest set of compatibility risks that can affect the requested release or change decision.
