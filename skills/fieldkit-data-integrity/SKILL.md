---
name: fieldkit-data-integrity
description: Verify that existing records retain their meaning across schema, migration, import, export, serialization, or storage changes. Use for persistent data compatibility, reversible local validation, and authorized repairs. Changes confined to presentation generally use ordinary UI checks.
---

# Data Integrity

Define how existing records should survive the change, then verify that meaning and recoverability using an isolated local fixture.

## Define the transition

Use the user's requirements, the schema, and available fixtures before asking about the data contract. Ask only if a remaining choice changes record meaning or recovery, such as which source wins a conflict, which record versions must be supported, or whether a missing field differs from an explicit null. Continue independent local checks under stated low-risk, reversible assumptions. Use the answer as a fixture expectation, version check, or recovery assertion.

1. Identify the authoritative store or format, the oldest supported input, the expected result, and which readers and writers may coexist. Inspect the real read and write paths, including batch jobs, versioned exports, and default values where relevant.
2. Separate structural validity from semantic invariants. Choose the invariants appropriate to the domain, such as stable identities, relationship cardinality, uniqueness within scope, totals, time zones, or value precision.
3. Identify legitimate transformations and the allowed treatment of unmappable or corrupt values. Keep surprising input visible through a bounded reject report or explicit error. Preserve the original value when later recovery depends on it.
4. Build representative synthetic fixtures or use local data already approved for this purpose. Include a prior-version record and only the edge cases relevant to the transform, such as absent versus `null`, zero, historical identifiers, legacy units, Unicode, or a repeated import identifier.

## Plan a reversible local run

- Work in a disposable store, ephemeral database, or copies of fixtures. Confirm the target before running a mutation. Retain the initial fixture so the same transition can be repeated.
- Keep the transform aligned with the production entry point. Test real readers and writers through the applicable application, command, or route wherever available.
- For multi-stage work, decide which stages can commit together and which need resumable progress. Use a stable record identity or cursor and keep progress consistent with its completed batch. Replaying a committed batch should preserve the expected result if retry is supported.
- Persist a stable logical operation key before a recoverable external write when the workflow supports it. On restart, use authoritative destination state to distinguish a commit whose acknowledgment was lost from an operation that never committed. Bind a receipt to the expected content and keep retries and older pending records compatible with the same logical operation.
- If prior versions may have advanced progress before a row committed, recover using durable per-record state or verified completed identities. Test reopening an earlier progress snapshot, a failed attempt, and a valid write between attempts. Verify converted values and revisions through both readers during overlap.
- For asynchronous work, verify the request identity or record revision at the write boundary. Validate the complete candidate result against the current contract before replacing accepted state. Exercise late success, repeated delivery, and a failed or incomplete candidate, and confirm which state a fresh reader sees after each case.
- When writers can overlap, make the final freshness check and state change one serialized operation for all relevant writers. Use the actual storage or execution primitive, such as a transaction with a conditional write or one shared lock for the in-memory check and commit. Stage and validate outside that boundary where safe. Check that a new request or operator edit cannot complete between the guard and the write.
- If versions coexist, exercise the required compatibility directions. Delay removal of fields or old readers until the observed deployment and retention constraints allow it.
- Decide how rollback recovers values that the new representation cannot express. For potentially lossy transitions, verify restoration from a local snapshot or lossless side record. Reverting the code alone cannot recover deleted information.

### Example of a compatibility decision

An old export stores a local calendar date and a new export stores an instant. Record whether the domain can supply a time and zone. If neither is available, keep the original date visible and test the chosen behavior explicitly. An assumed midnight in the current machine's time zone can shift a date when another reader opens the export.

When a field is derived by backfill, distinguish a computed value from a manually edited one in the expected results. A retried backfill must preserve manual edits if older jobs and interactive writers can overlap under the supported rollout.

## Check outcomes and failure behavior

Run the actual transition on the fixture. Read the result through a fresh instance, connection, or parser to establish what was persisted. Compare expected stable identities and values across the boundary. Use counts and totals for reconciliation, then compare samples or normalized per-record output to catch swapped identities and offsetting errors.

For exports, parse the generated file and compare the meaningful values with the authoritative fixture. When order or repeated rows carry meaning, include them in the assertions. For imports, check record and relationship counts, how rejected rows are represented, and what survives a retry.

Inject a failure near a state transition when partial results matter. Verify transaction rollback or resume from the committed boundary, then run the migration or import a second time where rerun is supported. Check that related records, indexes, or exported values still match the expected result.

### Exercise the compatibility you actually support

Use the version pair relevant to the rollout. A minimal local matrix for a format migration can include the following checks for each supported pair.

| Direction | Input | Outcome to inspect |
| --- | --- | --- |
| Earlier representation to current reader | Known earlier fixture | Identity and meaning after decoding through the reader |
| Current representation to earlier reader | New fixture from the actual writer | Advertised compatibility or the documented version error |
| Current reader and writer round trip | Conserved values and boundary cases | Stable meaning through write, reload, and export |

## Resolve discrepancies

Reproduce a mismatch from the retained fixture. When a repair is authorized, correct the responsible transform, reader, or writer and repeat the transition from the original fixture. Verify persistence on a fresh read and check replay where supported. For assessment work, report the failing invariant and the affected transition. If a required fixture or contract decision is unavailable, finish independent checks and identify the invariant that remains unverified.

## Record the evidence

Keep fixture identifiers or safe aggregate counts in the report. If a per-record comparison finds mismatches, give a limited example with synthetic identifiers or values and point to the failing local check. Record the reason for any allowed difference such as generated timestamps or a documented normalization.

Report the concrete invariant tested. For an invoice import, state whether every original ID was retained, amounts were equal after conversion to minor units, and the fixture's invalid currency row was explicitly rejected. Record the environment and fixture revision, before/after differences, and the restoration or retry path exercised. Flag any live environment, historical version, or concurrency condition outside the test evidence.
