def normalize(record):
    """Upgrade a version 1 record. Preserve extension fields."""
    result = dict(record)
    if result.get("version") == 1:
        result["retry_limit"] = result.pop("retries", 3) or 3
        result["version"] = 2
    return result
