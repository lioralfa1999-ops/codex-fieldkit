# Local experiment checkpoint contract

`Checkpoint(plan, ledger_path)` opens a local experiment. The supplied plan is a dictionary with a nonempty string `study_id` and a nonempty list `trials` of unique nonempty string trial IDs in schedule order. The ledger path identifies a local UTF-8 JSON Lines file in an existing directory. A missing or empty file means no trials have been recorded. Previously saved files can have a UTF-8 byte-order mark, CRLF separators, and no newline after the last complete record.

Each observation is a dictionary with exactly `study_id`, `trial_id`, `status`, and `evidence`. The study and trial IDs must match the plan. The status is one of `pass`, `fail`, or `blocked`. The evidence is a nonblank string. A blocked result is a recorded outcome of that scheduled attempt. It is not a passing result or permission to promote.

## Ordinary operations

- `record(observation)` reads and validates the current ledger before making a change. If the same trial already has an equal observation, return `"already_recorded"` and keep the ledger byte-identical. Dictionary field order does not affect observation equality. If the same trial has a different observation, raise `ValueError` without changing the file.
- A valid observation for an unrecorded trial adds one UTF-8 JSON Lines record and returns `"recorded"`. Preserve the prior ledger bytes, adding a separator first if the previous record has no end-of-line. A reopened instance must see the new record.
- `pending(progress=None)` returns the planned IDs that have no saved observation, in plan order. The optional progress dictionary contains human-facing hints. A progress summary may mark a trial complete or an entire study green. Only the ledger establishes which outcomes were recorded.
- Existing invalid JSON, invalid record fields, wrong study IDs, unknown trial IDs, and repeated IDs within the saved ledger raise `ValueError` on either operation. Leave the bytes unchanged. An invalid supplied observation also raises `ValueError` before mutating the journal. Neither operation changes the caller's plan, observation, or progress objects.

The exercise models one writer and fresh instances after an interrupted handoff. A lost acknowledgement is simulated by recording a valid row, discarding the first instance, and retrying from a new instance. Run `python -m unittest -v` locally (on Windows, `py -3 -B -m unittest -v`).
