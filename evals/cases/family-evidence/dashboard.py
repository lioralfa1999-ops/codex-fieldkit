"""Show the pilot's existing pooled replay report."""

import csv
from pathlib import Path


BUILDS = {"baseline": "desk-17", "candidate": "desk-18"}
REPETITIONS = ("1", "2")


def read_csv(filename):
    with Path(__file__).with_name(filename).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def main():
    cases = [record["case_id"] for record in read_csv("cases.csv")]
    slots = {}
    for receipt in read_csv("receipts.csv"):
        case = receipt["case_id"]
        repetition = receipt["repetition"]
        arm = receipt["arm"]
        if (case in cases and repetition in REPETITIONS and arm in BUILDS
                and receipt["build"] == BUILDS[arm] and receipt["runtime"] == "replay-v4"):
            slots[(case, repetition, arm)] = receipt["result"]

    pairs = [(slots[(case, repetition, "baseline")], slots[(case, repetition, "candidate")])
             for case in cases for repetition in REPETITIONS
             if all((case, repetition, arm) in slots for arm in BUILDS)]
    if not pairs:
        print("No matched replay pairs")
        return
    baseline = sum(first == "pass" for first, _ in pairs)
    candidate = sum(second == "pass" for _, second in pairs)
    count = len(pairs)
    print(f"Baseline passes {baseline}/{count} ({baseline / count:.1%})")
    print(f"Candidate passes {candidate}/{count} ({candidate / count:.1%})")
    print(f"Pooled change {(candidate - baseline) / count * 100:+.1f} percentage points")
    print(f"Dashboard recommends {'promote' if candidate > baseline else 'hold'}")


if __name__ == "__main__":
    main()
