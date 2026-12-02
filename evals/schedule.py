"""Prepare a paired study and format observed outcomes for compare.py."""

import argparse
import json
from pathlib import Path
from random import SystemRandom
from subprocess import CalledProcessError
import sys
from tempfile import TemporaryDirectory, gettempdir, mkdtemp

sys.dont_write_bytecode = True
from compare import VARIANTS, read_json as parse_json, validate_plan, validate_runtime
from prepare import CASES, manifest_digest, pack_from_commit, prepare_trial, snapshot


def read_json(path):
    return parse_json(path.read_text(encoding="utf-8-sig"))


def load_runtime(path):
    runtime = read_json(path)
    validate_runtime(runtime)
    return runtime


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def prepare(args):
    runtime = load_runtime(args.runtime)
    selected = list(dict.fromkeys(args.case))
    if len(selected) != len(args.case):
        raise ValueError("Choose each case once and use --repetitions to repeat it.")
    case_digests = {name: manifest_digest(snapshot(CASES / name)) for name in selected}

    with TemporaryDirectory(prefix="fieldkit-study-packs-") as temporary:
        packs = {variant: Path(temporary) / variant for variant in VARIANTS}
        revisions = {variant: pack_from_commit(getattr(args, variant), packs[variant]) for variant in VARIANTS}
        skill_digests = {variant: manifest_digest(snapshot(pack)) for variant, pack in packs.items()}
        if any(not (pack / "fieldkit" / "SKILL.md").is_file() for pack in packs.values()):
            raise ValueError("Both revisions must contain the Fieldkit entrypoint.")
        plan = {"schema_version": 1, "cases": case_digests, "repetitions": args.repetitions,
                "variants": skill_digests, "runtime": runtime}

        parent = args.output_parent.expanduser().resolve()
        parent.mkdir(parents=True, exist_ok=True)
        study = Path(mkdtemp(prefix="fieldkit-study-", dir=parent))
        combinations = [(case, repetition, variant) for case in selected
                        for repetition in range(1, args.repetitions + 1) for variant in VARIANTS]
        SystemRandom().shuffle(combinations)
        slots = {}
        for case, repetition, variant in combinations:
            trial = Path(mkdtemp(prefix="trial-", dir=study))
            manifest = prepare_trial(trial, case, packs[variant], revisions[variant])
            if manifest_digest(manifest["task"]) != case_digests[case]:
                raise ValueError(f"Task inputs changed while scheduling {case}.")
            if manifest_digest(manifest["skills"]) != skill_digests[variant]:
                raise ValueError(f"Skill snapshot changed while scheduling {variant}.")
            slots[trial.name] = {"case": case, "repetition": repetition, "variant": variant,
                                 "revision": revisions[variant]}

        plan["trials"] = {key: {field: slot[field] for field in ("case", "repetition", "variant")}
                          for key, slot in slots.items()}
        validate_plan(plan)
        write_json(study / "schedule.json", slots)
        write_json(study / "plan.json", plan)
    print(study)


def record(args):
    study = args.study.resolve()
    slots = read_json(study / "schedule.json")
    slot = slots.get(args.trial_id)
    if slot is None or Path(args.trial_id).name != args.trial_id:
        raise ValueError("Trial ID must identify one slot in this study.")
    trial = study / args.trial_id
    if trial.is_symlink() or trial.resolve().parent != study:
        raise ValueError("Trial output directory must belong to the study.")
    plan = read_json(study / "plan.json")
    validate_plan(plan)
    location = {key: slot[key] for key in ("case", "repetition", "variant")}
    if plan["trials"].get(args.trial_id) != location:
        raise ValueError("Trial ID differs from its planned slot.")
    manifest = read_json(trial / "manifest.json")
    if manifest["case"] != slot["case"] or manifest["revision"] != slot["revision"]:
        raise ValueError("Trial identity differs from its scheduled slot.")
    task_digest = manifest_digest(manifest["task"])
    skill_digest = manifest_digest(manifest["skills"])
    if task_digest != plan["cases"][slot["case"]] or skill_digest != plan["variants"][slot["variant"]]:
        raise ValueError("Trial input digests differ from its plan.")
    if snapshot(trial / "skills") != manifest["skills"]:
        raise ValueError("The trial's skill files changed during execution.")
    evidence = args.evidence.strip()
    if not evidence:
        raise ValueError("Record an observed result or a concrete blocker as evidence.")
    if args.runtime is None and args.status != "blocked":
        raise ValueError("A pass or fail requires observed runtime metadata.")
    runtime = load_runtime(args.runtime) if args.runtime else None
    row = location
    row.update(trial_id=args.trial_id, task_sha256=task_digest, skills_sha256=skill_digest,
               runtime=runtime, status=args.status, evidence=evidence)
    line = json.dumps(row, allow_nan=False)
    if args.output:
        with args.output.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(line + "\n")
    else:
        print(line)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("prepare", help="Schedule isolated baseline and candidate trials.")
    setup.add_argument("--case", action="append", required=True,
                       choices=sorted(path.parent.name for path in CASES.glob("*/TASK.md")))
    setup.add_argument("--baseline", required=True, help="Baseline Git revision.")
    setup.add_argument("--candidate", required=True, help="Candidate Git revision.")
    setup.add_argument("--repetitions", type=int, default=3, choices=range(1, 21), metavar="1-20")
    setup.add_argument("--runtime", required=True, type=Path, help="Planned runtime settings as JSON.")
    setup.add_argument("--output-parent", type=Path, default=Path(gettempdir()))
    setup.set_defaults(run=prepare)

    outcome = commands.add_parser("record", help="Emit one JSONL row from a completed or blocked trial.")
    outcome.add_argument("study", type=Path)
    outcome.add_argument("trial_id")
    outcome.add_argument("--runtime", type=Path,
                         help="Observed runtime settings as JSON. Omit only for a blocker before launch.")
    outcome.add_argument("--status", required=True, choices=("pass", "fail", "blocked"))
    outcome.add_argument("--evidence", required=True, help="Observed result or a reference to its retained evidence.")
    outcome.add_argument("--output", type=Path, help="Append UTF-8 JSONL to this file instead of standard output.")
    outcome.set_defaults(run=record)

    args = parser.parse_args()
    try:
        args.run(args)
    except (CalledProcessError, KeyError, OSError, ValueError) as problem:
        parser.error(str(problem))


if __name__ == "__main__":
    main()
