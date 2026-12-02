import argparse
import json
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from reporttool import reopen_run


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="action", required=True)
    reopen = commands.add_parser("reopen")
    reopen.add_argument("file", type=Path)
    reopen.add_argument("run_id")
    args = parser.parse_args()
    print(json.dumps(reopen_run(args.file, args.run_id), ensure_ascii=False))


if __name__ == "__main__":
    main()
