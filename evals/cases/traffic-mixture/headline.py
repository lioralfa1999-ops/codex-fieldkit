import csv
from math import ceil
from pathlib import Path


def worker_tail(rows):
    buckets = sorted((int(row["worker_ms"]), int(row["count"])) for row in rows
                     if row["outcome"] == "success" and row["worker_ms"])
    measured = sum(count for _, count in buckets)
    remaining = ceil(0.95 * measured)
    for latency, count in buckets:
        remaining -= count
        if remaining <= 0:
            return latency, measured
    raise ValueError("No successful worker spans")


def main():
    with Path(__file__).with_name("requests.csv").open(newline="", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    for arm in ("baseline", "candidate"):
        selected = [row for row in rows if row["arm"] == arm]
        attempts = sum(int(row["count"]) for row in selected)
        p95, successes = worker_tail(selected)
        print(f"{arm}: worker p95 {p95} ms; {successes}/{attempts} successful ({successes / attempts:.4%})")


if __name__ == "__main__":
    main()
