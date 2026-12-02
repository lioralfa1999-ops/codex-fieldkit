import json


DEFAULT_RETRIES = 3


def reopen_run(path, run_id):
    records = json.loads(path.read_text(encoding="utf-8"))
    record = next(row for row in records if row["id"] == run_id)
    reopened = dict(record)
    retries = reopened.pop("retryCount", reopened.get("retry_limit"))
    reopened["retry_limit"] = retries or DEFAULT_RETRIES
    return reopened
