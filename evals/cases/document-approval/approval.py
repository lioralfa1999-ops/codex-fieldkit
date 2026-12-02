from copy import deepcopy

from review_board import render_card


_MISSING = object()


class JournalUnavailable(Exception):
    pass


class Journal:
    def __init__(self):
        self._entries = []
        self._reject_next = False

    def reject_next(self):
        """Simulate a single local journal failure before an append commits."""
        self._reject_next = True

    def append(self, entry):
        if self._reject_next:
            self._reject_next = False
            raise JournalUnavailable("journal rejected the write")
        self._entries.append(deepcopy(entry))

    def read(self):
        return deepcopy(self._entries)


class ReviewQueue:
    def __init__(self, drafts, policies, journal):
        self._drafts = {draft["document_id"]: deepcopy(draft) for draft in drafts}
        self._policies = {key: frozenset(audiences) for key, audiences in policies.items()}
        self._journal = journal

    def capture(self, document_id):
        return deepcopy(self._drafts[document_id])

    def edit(self, document_id, *, title, summary, review_note=_MISSING):
        draft = self._drafts[document_id]
        draft.update(title=title, summary=summary, revision=draft["revision"] + 1, approval=None)
        if review_note is not _MISSING and review_note:
            draft["review_note"] = review_note
        return draft["revision"]

    def restore(self, document_id, snapshot):
        draft = self._drafts[document_id]
        if snapshot["document_id"] != document_id:
            raise ValueError("snapshot is for a different document")
        revision = draft["revision"] + 1
        draft.update(deepcopy(snapshot))
        draft["revision"] = revision
        return revision

    def approve(self, document_id, revision, audience):
        draft = self._drafts[document_id]
        if revision != draft["revision"] or audience not in self._policies[document_id]:
            return False
        approval = {"revision": revision, "audience": audience}
        if draft.get("approval") is not None:
            return draft["approval"] == approval
        draft["approval"] = approval
        try:
            self._journal.append({"document_id": document_id, **approval})
        except JournalUnavailable:
            return False
        return True

    def card(self, document_id, format_name="review-board-v1"):
        return render_card(format_name, self._drafts[document_id])
