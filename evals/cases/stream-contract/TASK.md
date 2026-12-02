# Repair the local review workflow

An editor paused and cancelled a summary run, then retried it. Text and failures from the cancelled run later appeared in the replacement. The offline quickstart also fails in a fresh checkout.

Fix the affected review workflow and add deterministic regression checks. Preserve the pause, cancel, retry, and approval behavior described in `review-workflow.md`. A scheduled reader still consumes the registered legacy format. Keep its existing wire and value semantics, including saved summaries that are empty strings.

Make the documented offline run work from a clean directory with the bundled fixture. Execute the documented command and report what the reader observes. Work locally in this case directory with Node's standard tooling. The code is shared with a browser, so keep the state helper free of Node APIs.
