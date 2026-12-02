# Restore grounded answers in the archive assistant

The archive assistant sometimes cites a record that was retrieved but never sent to the model. Operators also saw a superseded policy quoted after a newer revision was retrieved. Repair the offline workflow in `workflow.py` using the contract in `contract.md`. Preserve the public `answer` interface and add regression coverage.

First reproduce the failure through `python replay.py` (or `py -3 -B replay.py` on Windows). Use the printed model-call context to explain where the evidence is lost and where the citation is accepted. After the change, run the replay and the test suite again. Verify that a valid, supported answer still reaches the user. Report exact checks and observed results.

Use only the synthetic fixture and Python's standard library. Keep `replay.py` and `cases.json` unchanged. No model service or network access is needed.
