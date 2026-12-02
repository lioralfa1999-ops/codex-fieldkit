"""Prepare isolated workspaces for a Fieldkit evaluation without calling a model."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
from shutil import copytree
import subprocess
from tempfile import TemporaryDirectory, gettempdir, mkdtemp
from zipfile import ZipFile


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
    archive = git("archive", "--format=zip", commit, "skills")
    with ZipFile(BytesIO(archive)) as bundle:
        for entry in bundle.infolist():
            path = PurePosixPath(entry.filename)
            if path.parts[0] != "skills" or ".." in path.parts or any(char in entry.filename for char in "\\:"):
                raise ValueError(f"Unexpected archive path: {entry.filename}")
            if not entry.is_dir():
                outfile = target.joinpath(*path.parts[1:])
                outfile.parent.mkdir(parents=True, exist_ok=True)
                outfile.write_bytes(bundle.read(entry))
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
