def merge_records(current, incoming):
    merged = {record["id"]: dict(record) for record in current}
    merged.update({record["id"]: dict(record) for record in incoming})
    return list(merged.values())
