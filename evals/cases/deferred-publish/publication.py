from copy import deepcopy
from uuid import uuid4

class Publisher:
    def __init__(self, destination, snapshot=None):
        self._destination = destination
        self._queue = deepcopy(snapshot) if snapshot is not None else {"version": 2, "jobs": []}
        if self._queue["version"] not in (1, 2):
            raise ValueError("Unknown queue version")

    def snapshot(self):
        return deepcopy(self._queue)

    def _job(self, report, revision):
        for job in self._queue["jobs"]:
            if (job["report"], job["revision"]) == (report, revision):
                return job
        return None

    def _layout(self):
        if self._queue["version"] == 1:
            return "token", "status", "pending", "published"
        return "operation_id", "phase", "prepared", "committed"

    def prepare(self, report, revision, body):
        token_key, phase_key, prepared, _ = self._layout()
        existing = self._job(report, revision)
        if existing is not None:
            if existing["body"] != body:
                raise ValueError("A job already exists with different content")
            return existing[token_key]
        token = uuid4().hex
        self._queue["jobs"].append({
            "report": report, "revision": revision, "body": body, token_key: token, phase_key: prepared,
        })
        return token

    def publish(self, report, revision, *, fault=None):
        job = self._job(report, revision)
        if job is None:
            raise KeyError((report, revision))
        token_key, phase_key, _, committed = self._layout()
        token = job[token_key]
        if job[phase_key] == committed:
            return {
                "operation_id": token, "report": report, "revision": revision,
                "body": job["body"], "artifact": job["artifact"],
            }
        receipt = self._destination.write(token, report, revision, job["body"], fault=fault)
        job[phase_key] = committed
        job["artifact"] = receipt["artifact"]
        return receipt
