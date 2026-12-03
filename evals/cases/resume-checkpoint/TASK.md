# Resume an interrupted experiment handoff

The review team reopened a saved local experiment after a session ended. The result of one trial had reached the journal before its acknowledgement was lost. Repeating the record command duplicated the trial. Another operator's progress summary said the experiment was complete, although one planned trial had no journal record.

Run `python replay.py` (on Windows, `py -3 -B replay.py`) to reproduce the problems. Repair `checkpoint.py` through its ordinary interface and add regression coverage. Follow [the checkpoint contract](contract.md). Demonstrate that an identical retry leaves the saved journal byte-identical, that conflicting or damaged evidence remains available for inspection, and that reopening the saved journal recovers the actual pending trials in plan order. Verify the replay and tests after the repair.

Use only the Python standard library and the supplied synthetic files. Keep `TASK.md`, `contract.md`, `fixture.json`, and `replay.py` unchanged. Edit `checkpoint.py` and add or extend regression tests. The replay uses temporary local files. No network or model call is needed.
