import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
ROUTER = "fieldkit"
SPECIALISTS = {
    "fieldkit-change-impact",
    "fieldkit-data-integrity",
    "fieldkit-docs-maintenance",
    "fieldkit-interface-qa",
    "fieldkit-performance-triage",
    "fieldkit-regression-debug",
    "fieldkit-release-check",
    "fieldkit-security-review",
    "fieldkit-specification",
    "fieldkit-test-design",
}

MODULE = importlib.util.spec_from_file_location("installer", ROOT / "scripts" / "install.py")
installer = importlib.util.module_from_spec(MODULE)
MODULE.loader.exec_module(installer)


class FieldkitTests(unittest.TestCase):
    def test_pack_names_and_frontmatter(self):
        actual = {file.parent.name for file in SKILLS.glob("*/SKILL.md")}
        self.assertEqual(actual, SPECIALISTS | {ROUTER})
        for name in actual:
            with self.subTest(name=name):
                body = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
                start, metadata, instructions = body.split("---", 2)
                self.assertFalse(start)
                self.assertRegex(metadata, rf"(?m)^name: {name}$")
                self.assertRegex(metadata, r"(?m)^description: [^\s].{20,}$")
                self.assertGreater(len(instructions.strip()), 100)

    def test_router_resolves_all_specialists_once(self):
        router = SKILLS / ROUTER / "SKILL.md"
        links = re.findall(r"\[(fieldkit-[\w-]+)\]\(([^)]+)\)", router.read_text(encoding="utf-8"))
        self.assertEqual(len(links), len(SPECIALISTS))
        self.assertEqual({name for name, _ in links}, SPECIALISTS)
        for name, relative_path in links:
            with self.subTest(name=name):
                expected = SKILLS / name / "SKILL.md"
                self.assertEqual((router.parent / relative_path).resolve(), expected)
                self.assertTrue(expected.is_file())

    def test_router_links_resolve_for_its_optional_references(self):
        router = SKILLS / ROUTER / "SKILL.md"
        links = re.findall(r"\]\((references/[^)]+)\)", router.read_text(encoding="utf-8"))
        actual = {file.relative_to(router.parent).as_posix() for file in (router.parent / "references").rglob("*.md")}
        self.assertTrue(actual)
        self.assertEqual(set(links), actual)

    def test_install_then_repeat_preserves_contents(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "skills"
            expected = SPECIALISTS | {ROUTER}
            added, current = installer.install(SKILLS, destination)
            self.assertEqual(set(added), expected)
            self.assertFalse(current)
            self.assertEqual(installer.contents(destination), installer.contents(SKILLS))
            added, current = installer.install(SKILLS, destination)
            self.assertFalse(added)
            self.assertEqual(set(current), expected)

    def test_conflict_leaves_existing_files_and_skips_pack(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary)
            entrypoint = destination / "fieldkit-test-design" / "SKILL.md"
            entrypoint.parent.mkdir()
            entrypoint.write_text("User's existing skill", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                installer.install(SKILLS, destination)
            self.assertEqual(entrypoint.read_text(encoding="utf-8"), "User's existing skill")
            self.assertEqual(list(destination.iterdir()), [entrypoint.parent])

    def test_failed_staging_can_be_retried(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary)
            copytree = installer.shutil.copytree

            def fail_one_copy(source, target, *args, **kwargs):
                if source.name == "fieldkit-test-design":
                    raise OSError("simulated read failure")
                return copytree(source, target, *args, **kwargs)

            with patch.object(installer.shutil, "copytree", side_effect=fail_one_copy):
                with self.assertRaisesRegex(OSError, "simulated read failure"):
                    installer.install(SKILLS, destination)
            self.assertFalse(list(destination.iterdir()))
            added, _ = installer.install(SKILLS, destination)
            self.assertEqual(set(added), SPECIALISTS | {ROUTER})

    def test_evaluation_prepares_independent_copies_without_grader(self):
        with tempfile.TemporaryDirectory() as temporary:
            completed = subprocess.run(
                [sys.executable, "-B", str(ROOT / "evals" / "prepare.py"), "batch-retry",
                 "--runs", "2", "--output-parent", temporary],
                check=True, capture_output=True, text=True,
            )
            first, second = map(Path, completed.stdout.splitlines())
            self.assertNotEqual(first, second)
            self.assertEqual({path.name for path in first.iterdir()}, {"task", "skills", "manifest.json"})
            self.assertEqual({path.name for path in (first / "task").iterdir()},
                             {"TASK.md", "predictions.py", "test_predictions.py"})
            first_manifest = json.loads((first / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual((first / "manifest.json").read_bytes(), (second / "manifest.json").read_bytes())
            self.assertIn("fieldkit/references/model-work.md", first_manifest["skills"])
            (first / "task" / "predictions.py").write_text("# local trial edit", encoding="utf-8")
            self.assertNotEqual((first / "task" / "predictions.py").read_bytes(),
                                (second / "task" / "predictions.py").read_bytes())


if __name__ == "__main__":
    unittest.main()
