DEFAULT_QUOTA = 20


def remaining_quota(rule, used):
    limit = rule.get("limit") or DEFAULT_QUOTA
    return max(0, limit - used)
