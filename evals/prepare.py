"""Prepare isolated workspaces for a Fieldkit evaluation without calling a model."""

import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
from shutil import copytree
import subprocess
from tempfile import TemporaryDirectory, gettempdir, mkdtemp


ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "evals" / "cases"


def snapshot(root):
    return {
        path.relative_to(root).as_posix(): sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def manifest_digest(files):
    return sha256(json.dumps(files, sort_keys=True).encode("utf-8")).hexdigest()


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, stdout=subprocess.PIPE).stdout


def pack_from_commit(revision, target):
    commit = git("rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip()
    entries = git("ls-tree", "--full-tree", "-r", "-z", commit, "--", "skills")
    for entry in entries.rstrip(b"\0").split(b"\0"):
        if not entry:
            continue
        metadata, filename = entry.split(b"\t", maxsplit=1)
        mode, kind, object_id = metadata.decode("ascii").split()
        name = filename.decode("utf-8")
        path = PurePosixPath(name)
        if len(path.parts) < 2 or path.parts[0] != "skills" or ".." in path.parts or any(char in name for char in "\\:"):
            raise ValueError(f"Unexpected skill path in Git tree: {name}")
        if kind != "blob" or mode not in {"100644", "100755"}:
            raise ValueError(f"Expected a regular tracked file in the skill snapshot: {name}")
        outfile = target.joinpath(*path.parts[1:])
        outfile.parent.mkdir(parents=True, exist_ok=True)
        # Copy the committed blob without Git's checkout or archive conversion.
        outfile.write_bytes(git("cat-file", "blob", object_id))
    return commit


def prepare_trial(trial, case, source, revision):
    task = trial / "task"
    skills = trial / "skills"
    copytree(CASES / case, task)
    copytree(source, skills)
    manifest = {"case": case, "revision": revision, "task": snapshot(task), "skills": snapshot(skills)}
    (trial / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    case_names = sorted(path.parent.name for path in CASES.glob("*/TASK.md"))
    parser.add_argument("case", choices=case_names)
    parser.add_argument("--revision", help="Git revision for the skill snapshot. Defaults to the working tree.")
    parser.add_argument("--output-parent", type=Path, default=Path(gettempdir()))
    parser.add_argument("--runs", type=int, default=1, choices=range(1, 21), metavar="1-20")
    args = parser.parse_args()
    parent = args.output_parent.expanduser().resolve()
    parent.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(prefix="fieldkit-eval-pack-") as temporary:
        if args.revision:
            source = Path(temporary) / "skills"
            revision = pack_from_commit(args.revision, source)
        else:
            source = ROOT / "skills"
            revision = "working-tree"
        if not (source / "fieldkit" / "SKILL.md").is_file():
            raise ValueError("Fieldkit entrypoint is missing from the snapshot.")

        for _ in range(args.runs):
            trial = Path(mkdtemp(prefix=f"fieldkit-{args.case}-", dir=parent))
            prepare_trial(trial, args.case, source, revision)
            print(trial)


if __name__ == "__main__":
    main()
