# Codex Fieldkit

**Ten focused software skills and one coordinator for work that spans them.** Fieldkit helps Codex choose a workflow, carry evidence between steps, and verify the requested result. Each specialist works on its own. The coordinator loads the specialists a task actually needs.

Each workflow follows the task from intake through verification. When an unresolved choice changes the result, the specialist asks a domain-specific question and uses the answer in its checks. Clear, authorized work proceeds immediately.

## Install

Clone this repository, then copy the skills to your Codex user directory. The installer needs Python 3.10 or newer and uses the standard library.

```sh
git clone https://github.com/lioralfa1999-ops/codex-fieldkit.git
cd codex-fieldkit
python scripts/install.py
```

On Windows, use `py scripts/install.py` if `python` is unavailable. The default destination is `~/.agents/skills`. For a single project, run `python scripts/install.py --skills-dir /path/to/project/.agents/skills`.

The installer skips identical copies and reports conflicts before copying. To update a changed installation, move the copies you intend to replace to a backup outside Codex's skill search paths, then rerun the installer from the updated checkout. To install by hand, copy the desired skill folders from [`skills/`](skills/) as siblings.

Open a new Codex session and use `$fieldkit` for coordination, or invoke a specialist by name. Try either of these prompts.

```text
$fieldkit Fix the regression in draft restoration after refresh. Preserve older
saved drafts, add a reproduction that fails before the fix, and run it locally.

$fieldkit-release-check Check whether staging serves the expected build and
whether the export flow works there. Separate what you've verified by environment.
```

## The skills

| Skill | Use it when you need to… |
| --- | --- |
| [`fieldkit`](skills/fieldkit/SKILL.md) | Select and combine workflows, then verify the integrated result. |
| [`fieldkit-specification`](skills/fieldkit-specification/SKILL.md) | Translate a request into concrete acceptance criteria. |
| [`fieldkit-change-impact`](skills/fieldkit-change-impact/SKILL.md) | Trace a change to callers, contracts, and retained behavior. |
| [`fieldkit-regression-debug`](skills/fieldkit-regression-debug/SKILL.md) | Reproduce a failure, isolate its cause, and verify a fix. |
| [`fieldkit-test-design`](skills/fieldkit-test-design/SKILL.md) | Design stable checks that distinguish correct and broken behavior. |
| [`fieldkit-interface-qa`](skills/fieldkit-interface-qa/SKILL.md) | Exercise real flows across required viewports and input modes. |
| [`fieldkit-data-integrity`](skills/fieldkit-data-integrity/SKILL.md) | Verify migrations, exports, compatibility, and round trips. |
| [`fieldkit-performance-triage`](skills/fieldkit-performance-triage/SKILL.md) | Locate a bottleneck and compare measurements under matched conditions. |
| [`fieldkit-security-review`](skills/fieldkit-security-review/SKILL.md) | Review code defensively and verify protections within scope. |
| [`fieldkit-docs-maintenance`](skills/fieldkit-docs-maintenance/SKILL.md) | Validate instructions against repository sources and current entry points. |
| [`fieldkit-release-check`](skills/fieldkit-release-check/SKILL.md) | Verify readiness, rollout, and behavior at the authorized destination. |

## Verify and contribute

Run `python -m unittest discover -s tests -v` to check skill names, router links, installation, and conflict handling. The [examples](examples/) provide small local tasks for trying behavior in Codex.

For AI engineering, the coordinator can load [Model Work](skills/fieldkit/references/model-work.md) for pinned replay, independent holdouts, paired comparisons, and exact serving checks. The [behavior evaluations](evals/) exercise those decisions and check hard cases against isolated, versioned skill snapshots.

When proposing a workflow change, include the prompt or task, the decision or action the skill should improve, and the evidence from a representative run. Use synthetic or shareable fixtures. [MIT License](LICENSE)

If Fieldkit helps on a real task, a GitHub star helps others find it.
