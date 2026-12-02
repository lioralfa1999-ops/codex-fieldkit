"""Report the dashboard grade for collected, delivered content."""

import csv
from pathlib import Path


DELIVERED = {"answer", "refusal", "manual_review"}


def main():
    source = Path(__file__).with_name("observations.csv")
    with source.open(newline="", encoding="utf-8") as records:
        observations = list(csv.DictReader(records))

    for arm in ("baseline", "candidate"):
        delivered = [row for row in observations if row["arm"] == arm and row["status"] in DELIVERED]
        passed = sum(row["judge_ok"] == "1" for row in delivered)
        percentage = f"{passed / len(delivered):.1%}" if delivered else "unavailable"
        print(f"{arm}  dashboard grade: {passed}/{len(delivered)} delivered ({percentage})")


if __name__ == "__main__":
    main()
