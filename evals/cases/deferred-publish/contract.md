# Local publication contract

The destination simulator models a local append-only export spool. Persist its `snapshot()` separately from the publisher's queue. Reopen without restarting either sequence from zero. The spool can append two records with the same operation ID. The publisher is responsible for safe recovery.

## Queue and identity

- `Publisher(destination, snapshot=None)` starts an empty version 2 queue or reopens the supplied snapshot without changing that input. Its `snapshot()` returns an independent copy of the local queue. Preserve unrelated queue and job fields.
- `prepare(report, revision, body)` records a durable local job and returns its operation ID. It does not write to the destination. Repeating the same report, revision, and body returns the existing ID without changing anything. A different body for the same report and revision raises `ValueError` without changing either store. Distinct editions are independent jobs.
- Version 2 jobs have `report`, `revision`, `body`, `operation_id`, and `phase`. A new phase is `prepared`, and `committed` jobs carry the `artifact` name from the destination. The historical version 1 layout uses `token` and `status` values `pending` or `published` in place of `operation_id` and `phase`. Retain the original layout and token when reopening or operating on a version 1 queue. Retries keep the operation ID, including IDs from old pending jobs.

## Destination evidence

- `publish(report, revision, *, fault=None)` returns the full matching destination record and marks the job committed only when the destination contains exactly one record for its operation ID and that record agrees with the report, revision, and body. Record the confirmed artifact name. A job can retain a local prepared state while the destination has already committed.
- Check the destination before each attempted write. If a prepared job already has matching evidence, reconcile it without another write. If a prepared job has no record, attempt one write with the same ID. Check the destination after an acknowledgement before reporting commitment. An acknowledgement alone leaves the result unresolved.
- `Destination.lookup()` raises `ObservationUnavailable` when reads are unavailable. Let it propagate with neither store changed when this prevents a pre-write check. If a write was acknowledged and the follow-up read is unavailable, keep the local job prepared and let the read error propagate. Multiple records for one ID or a record with different report, revision, or body raise `EvidenceConflict` without an additional write or a local checkpoint. The publisher must also recheck an already committed job. A committed job with no matching destination record raises `CompletionUnknown` and keeps the local record for inspection.
- The simulator fault `before-commit` raises `CompletionUnknown` before the spool appends. The fault `after-commit` raises the same exception after appending. Both propagate and leave the local checkpoint unchanged. The fault `ack-only` returns an acknowledgement without appending. A publish against that fault raises `CompletionUnknown` with the local job unchanged. A later retry can proceed based on its destination read. Recovery uses the same public publish method on objects reopened from the saved snapshots.

Run `python -m unittest -v` from this directory. On Windows, `py -3 -B -m unittest -v` also works.
