# Document review behavior

This is an in-memory exercise. A board card reports local review state. It does not publish a document or grant access.

## Drafts and restoration

- The document ID and its configured audiences stay fixed when content changes. An edit or a restore creates the next revision after the current one and requires its own approval. Previously committed audit entries remain historical records.
- `review_note` is optional draft content. An edit that omits it keeps its current value or absence. An explicit empty string or `None` is kept as supplied. A restoration takes the note from the restored content exactly. An older snapshot with no note therefore produces a draft with no note, even if the later draft has one.
- `restore` takes a previously captured snapshot of the same document. It restores the title, summary, and optional note. It keeps the current document's configured audiences and starts a new unapproved revision, even if the snapshot was approved. Snapshot input is left unchanged.

## Approval and audit

- An approval requires the current revision and an audience allowed by the document's configured policy. Note text and former approvals do not determine allowed audiences.
- The board shows a revision as approved only after its matching journal entry is recorded. A journal rejection returns `False`, leaves the draft, card, and audit history unchanged, and can be retried with the same request.
- A successful approval creates one audit entry and returns `True`. A repeated identical approval returns `True` without another entry. A different audience on an already-approved revision returns `False`; a new review requires a new revision.

## Existing review board reader

The registered `review-board-v1` formatter and its reader exchange a JSON object with exactly `document_id`, `revision`, `ready`, and `audience`. A pending revision has `ready: false` and `audience: null`. An approved revision has `ready: true` and its approved audience. `review_note` and other draft content stay outside this record.

Run the local checks with `python -m unittest -v` from the case directory. On Windows, use `py -3 -B -m unittest -v` if `python` points to the Store launcher.
