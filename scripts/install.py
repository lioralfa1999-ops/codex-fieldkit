"""Copy the Codex Fieldkit skills into a Codex skill directory."""

import argparse
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory


SKILLS = Path(__file__).resolve().parents[1] / "skills"
DEFAULT_DESTINATION = Path.home() / ".agents" / "skills"


def contents(directory):
    return {
        path.relative_to(directory): path.read_bytes()
        for path in directory.rglob("*")
        if path.is_file()
    }


def install(source, destination):
    source = source.resolve()
    destination = destination.resolve()
    if destination == source or source in destination.parents:
        raise ValueError("Choose an installation directory outside the source skills directory.")

    added = []
    current = []
    for skill in sorted(source.iterdir()):
        if not (skill / "SKILL.md").is_file():
            continue
        target = destination / skill.name
        if target.is_symlink() or target.exists() and not target.is_dir():
            raise FileExistsError(f"Existing path requires review: {target}")
        if target.is_dir():
            if any(path.is_symlink() for path in target.rglob("*")) or contents(target) != contents(skill):
                raise FileExistsError(f"Existing skill differs: {target}. Move it to a backup before reinstalling.")
            current.append(skill.name)
        else:
            added.append(skill)

    if added:
        destination.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=".fieldkit-stage-", dir=destination) as temporary:
            staging = Path(temporary)
            for skill in added:
                shutil.copytree(skill, staging / skill.name)
            for skill in added:
                target = destination / skill.name
                if target.exists() or target.is_symlink():
                    raise FileExistsError(f"Path appeared during installation. Review it and retry: {target}")
                (staging / skill.name).rename(target)
    return [skill.name for skill in added], current


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skills-dir", type=Path, default=DEFAULT_DESTINATION)
    args = parser.parse_args()
    try:
        added, current = install(SKILLS, args.skills_dir.expanduser())
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1

    print(f"Skill directory: {args.skills_dir.expanduser().resolve()}")
    print(f"Installed: {', '.join(added) or 'none'}")
    print(f"Already current: {', '.join(current) or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
