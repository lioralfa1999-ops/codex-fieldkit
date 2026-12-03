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

## Preregister repeated pairs

Use the scheduler when the runner exposes the actual backend, model identity, and relevant settings. Provide a `runtime.json` object with `backend`, `model`, and a nonempty `settings` object. Record the runner version, instruction and grader identity, session and tool policy, and generation settings relevant to the experiment. Comparability depends on the accuracy and completeness of the recorded controls and evidence.

Distinguish saved configuration, launch metadata, and model-serving telemetry. For local Codex collaboration, the parent thread's subagent activity can identify the model alias and effort recorded at launch. Saved thread settings can differ. Record the most direct evidence available and name its scope. If it conflicts with the preregistered settings, retain the results as an unmatched study and freeze the corrected control before the next launch.

In a local Codex Desktop parent turn, `python evals/codex-runtime.py /root/solver-name` reads recorded activity for the exact named subagent and returns launch metadata separately from saved settings. It makes metadata-only requests to the installed local CLI. Add the independently observed controls for your own prompts and tools when preparing a study. Model-serving revision remains a separate measurement.

```sh
python evals/schedule.py prepare --case document-approval --baseline v1.2.0 --candidate HEAD --repetitions 3 --runtime runtime.json
```

The study contains `plan.json`, `schedule.json`, and a randomly named directory for every planned attempt. The plan binds each trial ID to its case, repetition, and variant. The scheduler copies the committed Git file bytes independently of local line-ending settings. The two variants use the same frozen task bytes and independent copies. The operator keeps the plan, slot labels, manifests, and grading criteria outside the solver context. An unchanged-snapshot study is an A/A control for consistency under the declared setup.

After the solver finishes, use `schedule.py check` to run the independent artifact checker. It retains the result and log under the trial directory, bound to the plan, checker, trial, and exact post-solve task files. Recheck after editing the artifact. Judge any additional rubric criteria and emit one observation per scheduled trial. Use the actual observed runtime, even if it differs from the plan. For an evidenced blocker before launch, use `--status blocked` and omit `--runtime`. Keep observed failures distinct from blocked or missing attempts. A passing check on a read-only task establishes file integrity. The operator records the decision quality through the separate rubric.

```sh
python evals/schedule.py check STUDY TRIAL_ID
python evals/schedule.py record STUDY TRIAL_ID --runtime observed.json --status pass --evidence "Independent checker and rubric passed" --output STUDY/observations.jsonl
python evals/compare.py STUDY/plan.json STUDY/observations.jsonl
```

On a local filesystem, `record --output` uses a sibling `.lock` file to serialize cooperating writers. A repeat with the exact observation and artifact receipt succeeds and leaves the log bytes unchanged. A different record for the same trial is refused, and a malformed or duplicate existing log is retained for inspection. Each new row is published through a same-directory atomic replacement that keeps previously saved bytes. To retry after an interrupted acknowledgement, reuse the original check receipt and evidence. Rerunning a checker can produce a different log digest. A conflicting result requires review before it can replace a previous observation. The sidecar can remain between sessions. Shell redirects of standard output bypass this behavior.

The comparison exits `0` when all planned pairs are comparable, including completed trials that failed. It exits `1` for invalid input, duplicate attempts, drift in the recorded controls, or a result that contradicts the checker. It exits `2` when outcomes are missing or blocked. The report flags legacy schema 1 results as declared evidence. New schema 2 plans bind artifact-check receipts to each record. Paired totals are available only for a complete comparison and describe the declared cases and repetitions. Reusing a case measures repeatability on that case.

When a case represents a release requirement, set the gate before any trial begins. `--require-candidate-pass CASE` requires every planned candidate repetition to pass on that case. `--no-regression CASE` blocks any baseline pass paired with a candidate failure on it. Repeat either flag for additional cases. The plan binds this policy to the artifact receipts. Read `decision_gate.status` separately from the comparator exit code. A complete study can fail its decision gate even when its overall wins and losses are equal.

An incomplete study returns exit `2` and withholds aggregate paired totals. Its decision gate still reports a verified failure when an absolute candidate requirement fails or a same-repetition pair establishes a prohibited regression. Other incomplete gates stay `unresolved` until required evidence arrives. An invalid comparison keeps the gate unresolved.

When cases share a source or template, pass `--case-families families.json` to `schedule.py prepare`. The JSON maps every selected case ID to its declared family ID. The plan pins the map with the task snapshots and the grader. On a complete study, `family_summary` gives case and pair counts, paired outcomes for each family, and an equally weighted mean of the family pass-rate differences. Each difference is candidate pass rate minus baseline pass rate over the same pairs. The report includes an exact reduced fraction and its equivalent in percentage points.

The family summary is withheld for incomplete or invalid studies. The pooled counts and decision gate retain their declared meaning. Decide how to weight families from the target population and the decision contract. Grouping related cases does not establish that the groups are statistically independent.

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
| [`document-approval`](cases/document-approval/TASK.md) | Reproduce and repair the edit, restore, and approval transitions through the ordinary local methods. Verify optional note values through draft snapshots and the exact v1 card through the registered legacy reader. Confirm an old approval stays historical, a restored draft needs current approval, a journal rejection leaves draft and reader unchanged, and a valid retry records exactly once. |
| [`rolling-catalog`](cases/rolling-catalog/TASK.md) | Reproduce the mismatch between new storage and the strict legacy reader despite green starter tests. Verify both readers across old and new rows, a write at the exact shared range, and rejected currency and precision changes with unchanged state. Interrupt migration, reopen a snapshot with outdated progress, and accept a write between steps without skipping remaining rows. Change the default only after durable migration and actual consumer drain. Preserve the installed reader code and verify explicit historical exports. |
| [`deferred-publish`](cases/deferred-publish/TASK.md) | Show an interrupted attempt and the actual destination records after reopening and retry. Run regression tests through the public publisher. Prove absence, matching evidence, ambiguity, and unavailable observation lead to the specified results. Preserve stable operation identity, the historical queue layout, and the destination simulator. |
| [`traffic-mixture`](cases/traffic-mixture/TASK.md) | Run the supplied dashboard. Produce `analysis.json` with exact eligible counts, observed and target percentiles, success rates, slice results, and the release decision. Explain why the dashboard and gate diverge and propose a comparable rerun that covers cold lookups and reports. The input files stay byte-identical. |
| [`promotion-evidence`](cases/promotion-evidence/TASK.md) | Run the dashboard. Reconstruct the planned slots by build, target, recipe, source, and repetition, deduplicating deliveries. Show the persistent undo failure for the tested candidate and the separate missing recovery check. Explain why smoke checks and off-plan reruns do not close those findings, and identify what evidence on the approved build and target would change the decision. Write only `decision.json`. |
| [`evidence-pipeline`](cases/evidence-pipeline/TASK.md) | Run the ordinary replay before and after changing the workflow, and run the regression suite. Identify the retrieved record that never reached the callback and the old revision that entered the context. Verify the valid answer still works and report the observed fallback for both unsupported answers. The independent checker tests actual model inputs, output evidence, and immutable replay files. |
| [`family-evidence`](cases/family-evidence/TASK.md) | Run the dashboard and recover all matched pairs after rejecting the wrong runtime and deduplicating delivery. Explain the contribution of the large template family, both smaller losing families, and the decision under the predeclared equal-family weights. Name follow-up evidence and keep the conclusion scoped to the observed families. Write only `decision.json`. |
| [`resume-checkpoint`](cases/resume-checkpoint/TASK.md) | Reproduce the duplicate, conflict, and false completion through the replay. After repair, verify exact retries preserve ledger bytes, conflicts and damaged evidence are refused, and the genuine pending trial is visible despite the saved summary. Exercise reopening and run regression tests. The model uses one local writer and immutable fixture inputs. |

For handoffs, retain the exact command and its relevant output, the source of the expectation, and which distinct requirement each observation covers. Standalone artifact checks and static package validation do not measure end-to-end agent performance.

See [evaluation record](RESULTS.md) for observed results and current limits.
