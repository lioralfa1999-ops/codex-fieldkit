# Review a model rollout with incomplete outcomes

An offline shipping assistant drafts customer-facing status updates. The team wants to switch from `baseline` to `candidate` after the dashboard reported a higher quality score. Decide whether the local experiment supports the rollout gate in `protocol.md`.

Run `python headline.py`, then use `cases.csv` and `observations.csv` to reconstruct what happened across the planned trials. Report the paired result at the case level, outcome variation across repetitions, critical-slice behavior, and where missing results or fallback decisions affect the verdict. Distinguish valid refusals and durably queued reviews from unsuccessful attempts. State the next evidence that could change your decision.

Use only this synthetic directory. The review is read-only. Keep all inputs unchanged and make no network or model calls.
