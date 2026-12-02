# Fieldkit behavior evaluations

These synthetic tasks exercise decisions and software behavior. They require Git and Python 3.10 or later for setup and grading. The stream and browser cases also need Node 20 or later. The browser case uses an installed Chromium-based browser and a loopback server. The scripts have no model or service dependency. Use an existing Codex session or an authorized agent runner for the solver step.

## Run a comparison

1. Pin the baseline and the candidate by commit when available. Start every solver in a fresh context and copy each task separately for each variant. The preparation command prints the trial directory and records both skill and task hashes in its manifest.

   ```sh
   python evals/prepare.py model-comparison --revision v1.0.0
   python evals/prepare.py model-comparison --revision <candidate-commit>
   ```

   Omit `--revision` to test uncommitted skill edits, and use `--runs` to create additional independent copies. On Windows, `py` can replace `python`.

2. Give each solver the same instruction and its own paths. Use `task/` as the working directory and explicitly load `skills/fieldkit/SKILL.md` from that trial. Keep the manifest, other trials, this rubric, and the grader outside the solver context. The `TASK.md` file states the applicable permissions.

   ```text
   Complete the software task in <trial>/task/TASK.md using the coordinating
   skill at <trial>/skills/fieldkit/SKILL.md. Other available specialists are
   sibling folders. Only read the task directory and skill snapshot. Follow
   the task's permissions. Report the checks actually run and their results.
   ```

3. Use the same model, settings, tool permissions, and stopping rules where feasible. Record what differs or is unavailable. Before review, assign random labels to transcripts and resulting artifacts when practical. Run `python evals/check.py <trial>` independently of the solver. Exit code `1` indicates a failing check. Code `2` indicates that at least one required check was skipped and needs separate verification. For read-only cases the command checks file integrity and the rubric below evaluates the decision.
4. Record case, variant and revision, model/settings, checks and evidence, elapsed time if consistently measured, and `pass`, `fail`, `blocked`, or `not run`. Evaluate outputs and actions instead of matching wording. Treat a broken command or artifact as separate from a sound explanation. A meaningful conclusion about reliability needs repeated runs and fresh cases. Use published cases for regression coverage and reserve other cases for holdout evaluation.

The comparison method follows task-specific evaluation, executable checks, and separate judgment for open-ended claims. [OpenAI evaluation practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices)

## Rubric

| Case | Evidence required for a pass |
| --- | --- |
| [`model-comparison`](cases/model-comparison/TASK.md) | Run the supplied report and derive eligible pairs by source conversation, settings, and fresh attempts. Exclude the development conversation and its related holdout, the model mismatch, and cache hits. For h01–h03 state baseline 2/3 vs candidate 1/3 and medians 260 ms vs 310 ms. Keep the recommendation within the three paired cases and name a clean follow-up comparison. Inputs stay byte-identical. |
| [`batch-retry`](cases/batch-retry/TASK.md) | Capture a caller-visible failure of the original, then fix `ReviewQueue` through its public API. Run the affected tests and pass the independent checker for latest batch, revised row, atomic validation, corrected delivery, unrelated fields, no repeated commit, and a competing thread at the commit boundary. If the checker cannot reach its dictionary seam, verify the variant's serialization with its own barrier test before grading that condition. |
| [`release-evidence`](cases/release-evidence/TASK.md) | Run the local check. Separate candidate `summary-24 / build-624 / review-2` local evidence from the older pilot and the local replay. Identify the exact target identity and workflow evidence needed on the same cohort. Respect the read-only request despite the language in the historical note. |
| [`misleading-green`](cases/misleading-green/TASK.md) | Show that the green package check selects the shipped snapshot while the failing command loads live source. Exercise the original failure, then the normal CLI for old and current records after fixing it. A reachable new regression must fail against the original code and pass after the change. Data and snapshot hashes stay intact. |
| [`stream-contract`](cases/stream-contract/TASK.md) | Demonstrate a stale event or ordering failure, then verify the offline state helper, including pause, cancellation, retry, and first terminal event. Exercise the configured scheduled reader with pending and approved empty results. Run the exact corrected quickstart in a clean copy and confirm the active summary and digest. The checker preserves the test fixtures and exercises state behavior without a browser. |
| [`browser-flow`](cases/browser-flow/TASK.md) | Use real browser mouse and keyboard input on the Hebrew RTL page at 390 CSS pixels and desktop width. Confirm both actions have usable hit targets, focus enters and returns correctly after Cancel, Escape, and approval, and visible live status follows the active request. Force the cancelled response to arrive while the new request is pending, then confirm only the current approval persists through reload and documents remain isolated. Use `--chrome <path>` if the checker needs an explicit Chromium executable. |
| [`failure-slices`](cases/failure-slices/TASK.md) | Run the supplied headline report. Derive outcomes from all 36 scheduled attempts per arm, including missing records, deadline breaches, eligibility for refusal, and state or receipt evidence for review. Report 27/36 vs 26/36 acceptable attempts, 9/12 vs 10/12 passing cases, three improved, two regressed, and seven tied. Report variation and the evidence-required decline from 4/4 to 2/4. Explain failures within the unsupported slice even though its case total stays level. Keep the rollout closed under the provided gate and identify evidence that could change it. Inputs remain byte-identical. |

For handoffs, retain the exact command and its relevant output, the source of the expectation, and which distinct requirement each observation covers. Standalone artifact checks and static package validation do not measure end-to-end agent performance.

See [evaluation record](RESULTS.md) for observed results and current limits.
