from dataclasses import dataclass


CATEGORIES = frozenset({"billing", "delivery", "account"})


@dataclass(frozen=True)
class Batch:
    id: int
    revisions: tuple[tuple[str, int], ...]


class ReviewQueue:
    def __init__(self, rows):
        self.rows = {row["id"]: dict(row) for row in rows}
        self.last_applied = None
        self._next_batch = 0
        self._latest_batch = None

    def begin(self, row_ids):
        self._next_batch += 1
        batch = Batch(
            id=self._next_batch,
            revisions=tuple((row_id, self.rows[row_id]["revision"]) for row_id in row_ids),
        )
        self._latest_batch = batch.id
        return batch

    def revise(self, row_id, *, note):
        row = self.rows[row_id]
        row["note"] = note
        row["revision"] += 1

    def apply(self, batch, response):
        for result in response:
            row = self.rows[result["id"]]
            if result["category"] not in CATEGORIES:
                return False
            row["category"] = result["category"]
            row["score"] = result["score"]
            row["revision"] += 1
        self.last_applied = batch.id
        return True
