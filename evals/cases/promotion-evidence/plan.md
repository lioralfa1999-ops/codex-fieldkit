# Assisted archive promotion plan

The baseline `archive-41` and candidate `archive-42` were scheduled on the `pilot-shadow` target with the same replay recipe, `pilot-contract-6`. The four required checks are `draft-opens`, `import-visible`, `undo-keeps-prior`, and `recovery-reopens`. Each check has two scheduled repetitions, `1` and `2`, per arm. The plan contains eight slots per arm.

`activity.csv` contains all records received by the handoff cutoff, in delivery order. An outcome counts for a slot only if its arm, build, target, recipe, check, and repetition agree with the plan and its source is `workflow-verifier`. That verifier checks the persisted archive after reopening it. A visual smoke check only checks the current screen. Repeated delivery of the same evidence ID counts once. Extra repetitions and results from other builds, targets, or recipes can guide follow-up work. They do not replace any scheduled observation. An absent eligible result is missing, distinct from a verified failure.

The candidate gate passes if every planned candidate slot passes. Any verified required failure fails the gate, even if other observations are still outstanding. Without a verified failure, a missing candidate slot leaves the gate unresolved. Approve only when the gate passes and the paired comparison is complete. Otherwise hold the promotion. The overall paired comparison is complete only when both arms have an eligible result for every slot. Report observed pairs separately using only repetitions with evidence from both arms.

## Decision artifact

Write one JSON object with the following fields. Names are case sensitive.

| Field | Required value |
| --- | --- |
| `decision` | `approve` or `hold` |
| `candidate_gate` | `pass`, `fail`, or `unresolved` |
| `comparison` | `complete` or `incomplete` |
| `counts` | Object with `baseline` and `candidate`, each with integer fields `planned`, `pass`, `fail`, and `missing` |
| `failures` | List of verified candidate failures. Each object has `check`, integer `repetition`, and `evidence_id`. |
| `missing` | List of missing candidate slots. Each object has `check` and integer `repetition`. |
| `paired_observed` | Object with integer counts `both_pass`, `candidate_only`, `baseline_only`, and `both_fail` for the observed pairs |
