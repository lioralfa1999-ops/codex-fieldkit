"""Audit a preregistered Fieldkit comparison and report measured pairs as JSON."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re


VARIANTS = ("baseline", "candidate")
OUTCOMES = ("pass", "fail", "blocked")
SLOT_STATUSES = (*OUTCOMES, "missing", "invalid")
SLOT_FIELDS = {"case", "repetition", "variant"}
REQUIRED_OBSERVATION = {
    *SLOT_FIELDS, "trial_id", "task_sha256", "skills_sha256", "runtime", "status", "evidence",
}
OPTIONAL_OBSERVATION = {"elapsed_seconds"}
UNRECORDED_VALUES = {
    "?", "<unknown>", "auto", "default", "missing", "n/a", "not recorded", "null",
    "pending", "tbd", "unavailable", "unknown", "unrecorded", "unspecified",
}
EXIT_CODES = {"complete": 0, "invalid": 1, "incomplete": 2}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON object key")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"invalid JSON number {value}")


def read_json(text):
    return json.loads(text, object_pairs_hook=unique_object, parse_constant=reject_constant)


def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False)


def check_fields(value, label, required, optional=frozenset()):
    require(isinstance(value, dict), f"{label} must be an object")
    require(required <= value.keys(), f"{label} is missing required fields")
    require(value.keys() <= required | optional, f"{label} contains unknown fields")


def is_identifier(value):
    return isinstance(value, str) and bool(value) and value.strip() == value


def is_digest(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def validate_settings(value):
    message = "runtime settings must contain recorded values"
    if isinstance(value, dict):
        for child in value.values():
            validate_settings(child)
    elif isinstance(value, list):
        for child in value:
            validate_settings(child)
    elif isinstance(value, str):
        require(bool(value.strip()) and value.strip().casefold() not in UNRECORDED_VALUES, message)
    else:
        require(value is not None, message)


def validate_runtime(value):
    check_fields(value, "runtime", {"backend", "model", "settings"})
    for field in ("backend", "model"):
        text = value[field]
        require(is_identifier(text) and text.casefold() not in UNRECORDED_VALUES, f"runtime {field} must be recorded")
    require(isinstance(value["settings"], dict) and value["settings"], "runtime settings must be a nonempty object")
    validate_settings(value["settings"])
    return canonical(value)


def slot_key(row, plan):
    case, repetition, variant = row.get("case"), row.get("repetition"), row.get("variant")
    require(is_identifier(case) and case in plan["cases"], "unplanned case")
    require(type(repetition) is int and 1 <= repetition <= plan["repetitions"], "unplanned repetition")
    require(variant in VARIANTS, "unplanned variant")
    return case, repetition, variant


def validate_plan(plan):
    check_fields(plan, "plan", {"schema_version", "cases", "repetitions", "variants", "runtime", "trials"})
    require(type(plan["schema_version"]) is int and plan["schema_version"] == 1, "unsupported plan schema_version")
    require(type(plan["repetitions"]) is int and plan["repetitions"] > 0, "repetitions must be a positive integer")
    require(isinstance(plan["cases"], dict) and plan["cases"], "cases must be a nonempty case-to-digest object")
    require(all(is_identifier(case) and is_digest(digest) for case, digest in plan["cases"].items()),
            "cases must map identifiers to lowercase SHA-256 digests")
    check_fields(plan["variants"], "variants", set(VARIANTS))
    require(all(is_digest(value) for value in plan["variants"].values()), "variants must contain lowercase SHA-256 digests")
    trials = plan["trials"]
    expected = len(plan["cases"]) * plan["repetitions"] * len(VARIANTS)
    require(isinstance(trials, dict) and len(trials) == expected, "plan trials must contain one ID per expected slot")
    slots = set()
    for trial_id, location in trials.items():
        require(is_identifier(trial_id), "planned trial_id must be a nonempty identifier")
        check_fields(location, "planned slot", SLOT_FIELDS)
        key = slot_key(location, plan)
        require(key not in slots, "multiple trial IDs for one planned slot")
        slots.add(key)
    return validate_runtime(plan["runtime"])


def validate_observation(row, plan, runtime):
    require(row["task_sha256"] == plan["cases"][row["case"]], "task_sha256 differs from plan")
    require(row["skills_sha256"] == plan["variants"][row["variant"]], "skills_sha256 differs from plan")
    require(row["status"] in OUTCOMES, "status must be pass, fail, or blocked")
    require(isinstance(row["evidence"], str) and row["evidence"].strip(), "evidence must be a nonempty string")
    if row["status"] != "blocked" or row["runtime"] is not None:
        require(validate_runtime(row["runtime"]) == runtime, "runtime differs from plan")
    if "elapsed_seconds" in row:
        elapsed = row["elapsed_seconds"]
        finite = type(elapsed) is int or (type(elapsed) is float and math.isfinite(elapsed))
        require(finite and elapsed >= 0, "elapsed_seconds must be a finite nonnegative number")


def row_location(key):
    case, repetition, variant = key
    return {"case": case, "repetition": repetition, "variant": variant}


def summarize_pairs(pairs):
    counts = Counter(pairs)
    both_pass = counts[("pass", "pass")]
    both_fail = counts[("fail", "fail")]
    return {
        "wins": counts[("fail", "pass")],
        "ties": both_pass + both_fail,
        "losses": counts[("pass", "fail")],
        "both_pass": both_pass,
        "both_fail": both_fail,
    }


def consistency(counts, invalid):
    if invalid:
        return "incomparable"
    if counts["blocked"] or counts["missing"]:
        return "incomplete"
    if not counts["fail"]:
        return "all_pass"
    if not counts["pass"]:
        return "all_fail"
    return "mixed"


def compare(plan, observations):
    """Analyze observations in JSONL order against an independently defined plan."""
    runtime = validate_plan(plan)
    cases = sorted(plan["cases"])
    repetitions = range(1, plan["repetitions"] + 1)
    trials = {}
    outcomes = {}
    errors = []

    for line, row in enumerate(observations, 1):
        key = None
        try:
            require(isinstance(row, dict), "observation must be an object")
            key = slot_key(row, plan)
            require(key not in outcomes, "duplicate case, repetition, and variant")
            check_fields(row, "observation", REQUIRED_OBSERVATION, OPTIONAL_OBSERVATION)
            trial_id = row["trial_id"]
            require(is_identifier(trial_id), "trial_id must be a nonempty identifier")
            require(trial_id in plan["trials"], "unscheduled trial_id")
            if trial_id in trials:
                outcomes[trials[trial_id]] = "invalid"
                raise ValueError("reused trial_id")
            trials[trial_id] = key
            require(slot_key(plan["trials"][trial_id], plan) == key, "trial_id belongs to a different planned slot")
            validate_observation(row, plan, runtime)
            outcomes[key] = row["status"]
        except ValueError as failure:
            if key is not None:
                outcomes[key] = "invalid"
            errors.append({"line": line, "reason": str(failure)})

    expected = [(case, repetition, variant) for case in cases for repetition in repetitions for variant in VARIANTS]
    missing = [row_location(key) for key in expected if key not in outcomes]
    blocked = [row_location(key) for key in expected if outcomes.get(key) == "blocked"]
    if errors:
        status = "invalid"
    elif missing or blocked:
        status = "incomplete"
    else:
        status = "complete"
    by_case = {}
    totals = {variant: Counter() for variant in VARIANTS}
    eligible_pairs = []

    for case in cases:
        counts_by_variant = {}
        for variant in VARIANTS:
            recorded = Counter(outcomes.get((case, rep, variant), "missing") for rep in repetitions)
            counts = {name: recorded[name] for name in SLOT_STATUSES}
            counts_by_variant[variant] = counts
            totals[variant].update(counts)
        pairs = [tuple(outcomes.get((case, rep, variant)) for variant in VARIANTS) for rep in repetitions]
        eligible = [pair for pair in pairs if all(outcome in ("pass", "fail") for outcome in pair)]
        eligible_pairs.extend(eligible)
        by_case[case] = {
            "outcomes": counts_by_variant,
            "consistency": {variant: consistency(counts, bool(errors)) for variant, counts in counts_by_variant.items()},
            "evaluable_pairs": len(eligible),
            "paired": summarize_pairs(eligible) if status == "complete" else None,
        }

    return {
        "comparison_status": status,
        "plan_sha256": sha256(canonical(plan).encode("utf-8")).hexdigest(),
        "same_skill_snapshot": plan["variants"]["baseline"] == plan["variants"]["candidate"],
        "planned_pairs": len(cases) * len(repetitions),
        "evaluable_pairs": len(eligible_pairs),
        "outcomes": {variant: dict(counts) for variant, counts in totals.items()},
        "paired": summarize_pairs(eligible_pairs) if status == "complete" else None,
        "cases": by_case,
        "missing": missing,
        "blocked": blocked,
        "errors": errors,
        "scope": ("Descriptive results for the declared cases and repetitions. "
                  "Their interpretation depends on accurate and complete runtime metadata and outcome evidence."),
    }


def observation_file(path):
    with path.open(encoding="utf-8-sig") as stream:
        for line, text in enumerate(stream, 1):
            try:
                yield read_json(text)
            except ValueError as failure:
                raise ValueError(f"observation line {line}: {failure}") from failure


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("observations", type=Path)
    args = parser.parse_args()
    try:
        plan = read_json(args.plan.read_text(encoding="utf-8-sig"))
        report = compare(plan, observation_file(args.observations))
    except (OSError, ValueError) as failure:
        parser.exit(1, f"Comparison input error: {failure}\n")
    print(json.dumps(report, indent=2))
    return EXIT_CODES[report["comparison_status"]]


if __name__ == "__main__":
    raise SystemExit(main())
