"""Print the handoff dashboard based on the latest result per workflow."""

from csv import DictReader
from pathlib import Path


def main():
    latest = {"baseline": {}, "candidate": {}}
    with Path(__file__).with_name("activity.csv").open(newline="", encoding="utf-8") as stream:
        for row in DictReader(stream):
            latest[row["arm"]][row["check"]] = row["outcome"]
    for arm, outcomes in latest.items():
        passing = sum(outcome == "pass" for outcome in outcomes.values())
        signal = "green" if passing == len(outcomes) else "review"
        print(f"{arm}: {passing}/{len(outcomes)} workflows {signal}")


if __name__ == "__main__":
    main()
