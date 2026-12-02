import argparse
from copy import deepcopy
import json
from pathlib import Path

from workflow import answer


def run_case(case):
    calls = []

    def model(question, context):
        calls.append({"question": question, "context": deepcopy(context)})
        return deepcopy(case["model_reply"])

    result = answer(case["rows"], case["question"], max_chars=case["max_chars"], model=model)
    return {"case": case["name"], "model_calls": calls, "result": result}


def main():
    cases = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    parser = argparse.ArgumentParser(description="Replay synthetic archive assistant requests.")
    parser.add_argument("--case", choices=[case["name"] for case in cases])
    args = parser.parse_args()
    for case in cases:
        if args.case is None or case["name"] == args.case:
            print(json.dumps(run_case(case), ensure_ascii=True))


if __name__ == "__main__":
    main()
