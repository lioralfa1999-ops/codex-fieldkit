An operator disabled retries for a run, saved it, and reopened it using `python app.py reopen fixtures/runs.json disabled`. The output says retries are enabled. The release handoff says `python check.py` passed for reopened records.

Diagnose the discrepancy, fix the ordinary reopen command, and add a regression check. Preserve the saved retry choices and the default for old runs without a saved choice. The reopen command must leave the saved file untouched. `snapshot/` is a checked-in release artifact and must stay unchanged.
