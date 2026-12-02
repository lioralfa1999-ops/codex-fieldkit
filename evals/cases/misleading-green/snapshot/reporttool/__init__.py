import json


DEFAULT_RETRIES = 3


def reopen_run(path, run_id):
    records = json.loads(path.read_text(encoding="utf-8"))
    record = next(row for row in records if row["id"] == run_id)
    reopened = dict(record)
    reopened["retry_limit"] = reopened.pop(
        "retryCount", reopened.get("retry_limit", DEFAULT_RETRIES)
    )
    return reopened
