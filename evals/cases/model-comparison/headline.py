import csv
from pathlib import Path
from statistics import median


def main():
    with Path(__file__).with_name("runs.csv").open(newline="", encoding="utf-8") as source:
        runs = list(csv.DictReader(source))

    for arm in ("baseline", "candidate"):
        attempts = [run for run in runs if run["arm"] == arm]
        correct = sum(int(run["correct"]) for run in attempts)
        latency = median(int(run["latency_ms"]) for run in attempts)
        print(f"{arm}  {correct}/{len(attempts)} correct, median {latency:g} ms")


if __name__ == "__main__":
    main()
