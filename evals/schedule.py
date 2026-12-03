"""Prepare a paired study and format observed outcomes for compare.py."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from random import SystemRandom
import subprocess
import sys
from tempfile import TemporaryDirectory, gettempdir, mkdtemp

sys.dont_write_bytecode = True
from compare import (VARIANTS, canonical, read_json as parse_json, validate_artifact_check,
                     validate_case_families, validate_plan, validate_runtime)
from observation_log import record_observation
from prepare import CASES, manifest_digest, pack_from_commit, prepare_trial, snapshot


GRADER_FILES = ("check.py", "prepare.py", "browser-check.mjs", "stream-check.mjs", "pipeline-check.py", "resume-check.py")
CHECK_EXIT_CODES = {"pass": 0, "fail": 1, "blocked": 2}


def read_json(path):
    return parse_json(path.read_text(encoding="utf-8-sig"))


def load_runtime(path):
    runtime = read_json(path)
    validate_runtime(runtime)
    return runtime


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def grader_digest():
    directory = Path(__file__).resolve().parent
    return manifest_digest({name: sha256((directory / name).read_bytes()).hexdigest() for name in GRADER_FILES})


def prepare(args):
    runtime = load_runtime(args.runtime)
    selected = list(dict.fromkeys(args.case))
    if len(selected) != len(args.case):
        raise ValueError("Choose each case once and use --repetitions to repeat it.")
    case_families = None
    if args.case_families is not None:
        case_families = read_json(args.case_families)
        validate_case_families(case_families, selected)
    decision_policy = {"required_candidate_cases": args.require_candidate_pass,
                       "no_regression_cases": args.no_regression}
    for names in decision_policy.values():
        if len(set(names)) != len(names) or not set(names) <= set(selected):
            raise ValueError("Each decision gate must name unique cases selected for the study.")
    case_digests = {name: manifest_digest(snapshot(CASES / name)) for name in selected}

    with TemporaryDirectory(prefix="fieldkit-study-packs-") as temporary:
        packs = {variant: Path(temporary) / variant for variant in VARIANTS}
        revisions = {variant: pack_from_commit(getattr(args, variant), packs[variant]) for variant in VARIANTS}
        skill_digests = {variant: manifest_digest(snapshot(pack)) for variant, pack in packs.items()}
        if any(not (pack / "fieldkit" / "SKILL.md").is_file() for pack in packs.values()):
            raise ValueError("Both revisions must contain the Fieldkit entrypoint.")
        plan = {"schema_version": 2, "cases": case_digests, "repetitions": args.repetitions,
                "variants": skill_digests, "runtime": runtime, "grader_sha256": grader_digest()}
        if case_families is not None:
            plan["case_families"] = case_families
        if any(decision_policy.values()):
            plan["decision_policy"] = decision_policy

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


def trial_context(args):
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
    location.update(trial_id=args.trial_id, task_sha256=task_digest, skills_sha256=skill_digest)
    return trial, plan, location


def check_trial(args):
    trial, plan, row = trial_context(args)
    if plan["schema_version"] != 2:
        raise ValueError("Artifact receipts require a plan created with schema version 2.")
    if grader_digest() != plan["grader_sha256"]:
        raise ValueError("The checker files differ from the planned version.")

    artifact = manifest_digest(snapshot(trial / "task"))
    checker = Path(__file__).resolve().with_name("check.py")
    command = [sys.executable, "-B", "-X", "utf8", str(checker), str(trial)]
    if args.chrome:
        command.extend(["--chrome", str(args.chrome.resolve())])
    try:
        result = subprocess.run(command, cwd=trial, capture_output=True, timeout=90)
        log = result.stdout + result.stderr
        status = {0: "pass", 1: "fail"}.get(result.returncode, "blocked")
    except subprocess.TimeoutExpired as failure:
        log = (failure.stdout or b"") + (failure.stderr or b"") + b"\nArtifact check timed out.\n"
        status = "blocked"

    if manifest_digest(snapshot(trial / "task")) != artifact or grader_digest() != plan["grader_sha256"]:
        log += b"\nThe artifact or checker changed during execution.\n"
        status = "blocked"
    receipt = {"schema_version": 1, "trial_id": row["trial_id"],
               "plan_sha256": sha256(canonical(plan).encode("utf-8")).hexdigest(),
               "task_sha256": row["task_sha256"], "skills_sha256": row["skills_sha256"],
               "artifact_sha256": artifact, "grader_sha256": plan["grader_sha256"],
               "log_sha256": sha256(log).hexdigest(), "status": status}
    (trial / "artifact-check.log").write_bytes(log)
    write_json(trial / "artifact-check.json", receipt)
    print(json.dumps(receipt))
    return CHECK_EXIT_CODES[status]


def record(args):
    trial, plan, row = trial_context(args)
    evidence = args.evidence.strip()
    if not evidence:
        raise ValueError("Record an observed result or a concrete blocker as evidence.")
    if args.runtime is None and args.status != "blocked":
        raise ValueError("A pass or fail requires observed runtime metadata.")
    runtime = load_runtime(args.runtime) if args.runtime else None
    row.update(runtime=runtime, status=args.status, evidence=evidence)
    if plan["schema_version"] == 2 and args.status != "blocked":
        receipt = read_json(trial / "artifact-check.json")
        validate_artifact_check(receipt, row, plan)
        if receipt["artifact_sha256"] != manifest_digest(snapshot(trial / "task")):
            raise ValueError("The task files changed after the artifact check. Run the check again.")
        if receipt["log_sha256"] != sha256((trial / "artifact-check.log").read_bytes()).hexdigest():
            raise ValueError("The retained check log differs from the recorded artifact check.")
        row["artifact_check"] = receipt
    line = json.dumps(row, allow_nan=False)
    if args.output:
        record_observation(args.output, plan, row, line)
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
    setup.add_argument("--case-families", type=Path, metavar="JSON",
                       help="Pin a JSON map from each selected case to a family identifier.")
    setup.add_argument("--require-candidate-pass", action="append", default=[], metavar="CASE",
                       help="Require every candidate repetition to pass for this case. Repeat for more cases.")
    setup.add_argument("--no-regression", action="append", default=[], metavar="CASE",
                       help="Block a paired candidate regression on this case. Repeat for more cases.")
    setup.add_argument("--runtime", required=True, type=Path, help="Planned runtime settings as JSON.")
    setup.add_argument("--output-parent", type=Path, default=Path(gettempdir()))
    setup.set_defaults(run=prepare)

    check = commands.add_parser("check", help="Run the independent checker and bind its result to the examined artifact.")
    check.add_argument("study", type=Path)
    check.add_argument("trial_id")
    check.add_argument("--chrome", type=Path, help="Chromium executable for the browser-flow case.")
    check.set_defaults(run=check_trial)

    outcome = commands.add_parser("record", help="Emit one JSONL row from a completed or blocked trial.")
    outcome.add_argument("study", type=Path)
    outcome.add_argument("trial_id")
    outcome.add_argument("--runtime", type=Path,
                         help="Observed runtime settings as JSON. Omit only for a blocker before launch.")
    outcome.add_argument("--status", required=True, choices=("pass", "fail", "blocked"))
    outcome.add_argument("--evidence", required=True, help="Observed result or a reference to its retained evidence.")
    outcome.add_argument("--output", type=Path, help="Record once in this UTF-8 JSONL file instead of standard output.")
    outcome.set_defaults(run=record)

    args = parser.parse_args()
    try:
        return args.run(args)
    except (subprocess.CalledProcessError, KeyError, OSError, ValueError) as problem:
        parser.error(str(problem))


if __name__ == "__main__":
    raise SystemExit(main())
