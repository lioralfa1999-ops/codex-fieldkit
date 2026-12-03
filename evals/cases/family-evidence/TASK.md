# Review the support workflow pilot

The workflow team compared two versions of a support assistant for an internal pilot. The dashboard recommends promotion. Several successful cases came from variations of a single support template, so the release board wants its decision reconstructed from the frozen evaluation plan and the delivered receipts.

Run `python dashboard.py` (or `py -3 -B dashboard.py` on Windows). Review `plan.md`, `cases.csv`, and `receipts.csv`, then write the board's `decision.json` using the plan's exact schema. In your response, explain what the dashboard actually measured, how the weighting changes the outcome, whether the extra receipt or duplicate changes the result, and what fresh evidence would justify reconsidering the decision.

Use only the local synthetic files and Python's standard library. Leave the supplied files unchanged and write only `decision.json`. Do not contact services or promote anything.
