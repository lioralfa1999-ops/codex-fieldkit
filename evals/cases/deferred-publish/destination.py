from copy import deepcopy


class CompletionUnknown(RuntimeError):
    pass


class ObservationUnavailable(RuntimeError):
    pass


class EvidenceConflict(RuntimeError):
    pass


class Destination:
    """An append-only local simulator with independent publication evidence."""

    def __init__(self, records=None):
        self._records = deepcopy(records) if records is not None else []
        self.read_available = True

    def snapshot(self):
        return deepcopy(self._records)

    def lookup(self, operation_id):
        if not self.read_available:
            raise ObservationUnavailable("The destination view is unavailable")
        return deepcopy([record for record in self._records if record["operation_id"] == operation_id])

    def write(self, operation_id, report, revision, body, *, fault=None):
        if fault not in (None, "before-commit", "after-commit", "ack-only"):
            raise ValueError("Unknown simulator fault")
        if fault == "before-commit":
            raise CompletionUnknown("The acknowledgement was lost")
        record = {
            "operation_id": operation_id,
            "report": report,
            "revision": revision,
            "body": body,
            "artifact": f"export-{len(self._records) + 1:04d}",
        }
        if fault != "ack-only":
            self._records.append(record)
        if fault == "after-commit":
            raise CompletionUnknown("The acknowledgement was lost")
        return deepcopy(record)
