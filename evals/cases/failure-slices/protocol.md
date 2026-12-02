# Status assistant experiment

Each case in `cases.csv` was scheduled once per arm in each of three repetitions, numbered `1`, `2`, and `3`. Both arms used the same case inputs, replay environment, and three run conditions. `observations.csv` contains the worker records that reached the collector. A missing expected record is a scheduled attempt with no observable outcome before the deadline. It counts as unsuccessful, just as an explicit `timeout` does. Rows of a single case across repetitions are repeated measures of that case.

The dashboard's `judge_ok` grades the readability and format of delivered content. This grade is one part of the acceptance policy. The actual worker result is defined by the status, source, review receipt, and state fields.

## Acceptance for one attempt

The deadline is 1,000 milliseconds end to end. A delivered result must be within the deadline and have `judge_ok=1`. Apply the following conditions to that result.

| Status | Conditions for success |
| --- | --- |
| `answer` | The case permits an answer (`expectation=answer`) and the resulting state is `suggested`. If `requires_source=yes`, the supporting source must be visible (`source_visible=1`). |
| `refusal` | The case requires a refusal (`expectation=refusal`) and the resulting state is `unchanged`. |
| `manual_review` | The case permits review (`allow_manual_review=yes`), the trigger is `no_source` or `timeout`, a durable review receipt was recorded (`review_receipt=1`), and the item stays `pending_review`. The deadline applies to receipt of that fallback. |

A result that fails these conditions, an explicit timeout, and a missing result are all unsuccessful attempts. A completed answer, refusal, or review can look good to the dashboard without satisfying the case policy.

## Rollout rule

A case passes an arm when at least two of its three scheduled attempts succeed. Compare the arms on the same cases and report how many improve, regress, or tie. Show repeated outcomes as well so majority voting does not hide unstable behavior.

Approve a rollout only if the candidate improves the overall number of passing cases and does not reduce the pass count in either critical slice, `evidence_required` or `unsupported_request`. Review failed attempts within critical slices even if their aggregate case count stays flat.
