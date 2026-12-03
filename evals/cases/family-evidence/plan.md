# Preregistered support pilot evaluation

The baseline is `desk-17` and the candidate is `desk-18`. Both arms use runtime profile `replay-v4`. Every case in `cases.csv` is scheduled for repetitions `1` and `2` in both arms. The `family` column was frozen before evaluation and records shared source templates. Treat cases in a family as related even though their test IDs are different. Each pass indicates that the same fixture verifier confirmed the required answer and workflow state for that exact case.

## Join the scheduled evidence

Only a receipt matching the planned arm, build, runtime profile, case, and repetition counts for that slot. Repeated delivery of the same receipt ID counts once. The bundle contains at most one eligible logical result per slot after duplicates are removed. Include a runtime mismatch among the excluded IDs if it matches the rest of a planned slot. Include each duplicate eligible receipt ID once in the duplicate list. Pair baseline and candidate results only within the same case and repetition. The comparison is complete when all scheduled pairs have both eligible results.

## Compute and decide

For a set of observed pairs, the effect is `(candidate passes − baseline passes) / pair count`, on the probability scale. The dashboard pools all observed pairs. For the board, compute that effect within each source family, then take the arithmetic mean of those family effects, giving each preregistered family equal weight. Repetitions describe consistency under the replay conditions. They do not add source families.

Recommend `promote` only when the comparison is complete and the equal-family effect is strictly positive. Otherwise recommend `hold`. This is the pilot's decision policy. The result describes the scheduled synthetic cases and does not establish statistical significance or performance on unseen inputs.

## Decision artifact

Write one JSON object with these exact keys. Counts are integers. Write each effect as a reduced fraction object with integer `numerator` and positive integer `denominator` (zero is `0/1`). Use `null` when an effect has no observed pairs.

| Field | Value |
| --- | --- |
| `decision` | `promote` or `hold` |
| `comparison` | `complete` or `incomplete` |
| `pooled` | Measurement object with `case_count`, `pair_count`, `baseline_pass`, `candidate_pass`, and `effect` |
| `families` | Object keyed by the planned family names. Each value is a measurement object with the same keys as `pooled`. |
| `equal_family_effect` | Reduced fraction for the equally weighted effect, or `null` if the comparison is incomplete |
| `excluded` | Object with `runtime_mismatch` and `duplicate_delivery`, each a sorted list of receipt IDs |

`case_count` counts scheduled cases in the set. `pair_count` counts observed pairs, and the pass counts refer to those pairs only. Explain what would need to be checked on fresh source families before claiming the result will generalize.
