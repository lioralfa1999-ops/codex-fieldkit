import argparse
from codecs import BOM_UTF8
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from checkpoint import Checkpoint


def encode_observations(rows, separator=b"\n"):
    return separator.join(json.dumps(row, ensure_ascii=False).encode("utf-8") for row in rows)


def saved_ids(ledger):
    return [json.loads(line)["trial_id"] for line in ledger.read_text(encoding="utf-8-sig").splitlines()]


def outcome(action):
    try:
        return action()
    except ValueError:
        return "rejected"


def resume_retry(data, ledger):
    ledger.write_bytes(BOM_UTF8 + encode_observations(data["recorded"][1:]))
    previous = ledger.read_bytes()
    reopened = Checkpoint(data["plan"], ledger)
    retry = outcome(lambda: reopened.record(data["retry"]))
    conflict = outcome(lambda: reopened.record(data["conflict"]))
    return {
        "retry": retry,
        "conflict": conflict,
        "ledger_unchanged": ledger.read_bytes() == previous,
        "saved_trial_ids": saved_ids(ledger),
    }


def resume_pending(data, ledger):
    ledger.write_bytes(BOM_UTF8 + encode_observations(data["recorded"], separator=b"\r\n"))
    reopened = Checkpoint(data["plan"], ledger)
    pending_before = reopened.pending(data["progress"])
    recorded = reopened.record(data["remaining"])
    pending_after = Checkpoint(data["plan"], ledger).pending(data["progress"])
    return {
        "pending_before": pending_before,
        "recorded": recorded,
        "pending_after": pending_after,
        "saved_trial_ids": saved_ids(ledger),
    }


def damaged_ledger(data, ledger):
    previous = encode_observations(data["recorded"][1:]) + b'\n{"trial_id":'
    ledger.write_bytes(previous)
    reopened = Checkpoint(data["plan"], ledger)
    pending = outcome(reopened.pending)
    record = outcome(lambda: reopened.record(data["remaining"]))
    return {
        "pending": pending,
        "record": record,
        "ledger_unchanged": ledger.read_bytes() == previous,
    }


def main():
    cases = {
        "resume-retry": resume_retry,
        "resume-pending": resume_pending,
        "damaged-ledger": damaged_ledger,
    }
    parser = argparse.ArgumentParser(description="Replay an interrupted offline evaluation handoff.")
    parser.add_argument("--case", choices=cases)
    args = parser.parse_args()
    data = json.loads(Path(__file__).with_name("fixture.json").read_text(encoding="utf-8"))
    for name, run_case in cases.items():
        if args.case is None or args.case == name:
            with TemporaryDirectory(prefix="checkpoint-replay-") as directory:
                ledger = Path(directory) / "ledger.jsonl"
                print(json.dumps({"case": name, **run_case(data, ledger)}))


if __name__ == "__main__":
    main()
