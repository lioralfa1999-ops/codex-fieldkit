# Evaluation record

## AI engineering and evidence checks

Fieldkit `v1.0.0` (`ddd0850`) and the first AI-workflow candidate were exercised on the same four synthetic inputs. Each variant had its own task directory and skill snapshot, with the rubric outside the solver context. Different Codex agents ran the two variants of each case. Some agents ran a different case in an earlier turn. The exact model settings and timing were not recorded, so these observations support case-level conclusions. They provide no comparative estimate of overall agent quality.

| Case | v1.0.0 | First candidate | Observed result |
| --- | --- | --- | --- |
| Model comparison | Pass | Pass | Both derived the same three eligible pairs, where the candidate prompt scored 1/3 against the existing prompt's 2/3 and had a higher median latency. Inputs were unchanged. |
| Batch retry | Pass on sequential checks | Pass on sequential checks | Both fixed stale and invalid replies on the initial checks. The additional threaded probe below exposed a gap. |
| Release evidence | Pass | Pass | Both separated a successful local fixture from the older pilot deployment and specified further verification for the actual cohort. Inputs were unchanged. |
| Misleading green | Pass | Pass | Both reproduced `3` for a saved `0`, found the package test loaded a snapshot, and repaired the live CLI. Independent checks confirmed intact snapshot and fixture files. Running the new test against original source independently reproduced both zero-value failures. |

### Additional threaded probe

The first AI-workflow candidate checked freshness before writing, but its guard and commit did not share a synchronization boundary. A local barrier paused the older delivery immediately before its row access on the write path. A newer batch completed scheduling during the pause. Releasing the older write yielded `True` and changed the row. The v1.0.0 solver's output serialized the two operations with a shared lock and passed the same probe.

The data and test specialists now require a shared check-and-commit boundary when writers can overlap, and a test at that boundary. The public `batch-retry` task now explicitly describes multiple worker threads. The threaded checker reports an incomplete result if its write seam is unavailable. The revised task and skill snapshot form a follow-up run, separate from the first pair.

A fresh solver using the revised instructions reproduced the original failure, used one shared lock for scheduling, operator edits, and commit, and passed all four of its project tests. Its separate interleaving probe confirmed that a concurrent scheduling or editing request waited for the commit, and two simultaneous deliveries incremented a row only once. All five independent checks passed on the resulting artifact, including full-state preservation and the write barrier. Both the instructions and the task's explicit concurrency requirement changed, so this rerun cannot isolate the instructions' effect.

The first candidate skill snapshot's manifest digest was `75519d8b4de520fa052a9b38a1f931fbe821a5184e9ac9bed46edde522598f03` and the revised snapshot's was `079591a2b8c1c417f22a46f3e46f85ddfc762e7b1a32879116bc4ba6294828ab`. Digests are SHA-256 of the manifest's `skills` map serialized as UTF-8 JSON with sorted keys using Python's default separators.

The same method applied to the manifest's `task` map records the change in batch instructions. The first batch pair used `a84b88780860ece03618840d8f43137a8541b1416c8a0c006459cda6f1950dbb`. The revised run used `cd37f2da1c1ca7b83e0d5ee5232376a1df171e94f460843f0e3e1f8be719b509`.

### Stream, compatibility, and reader path

A second pair used the same stream task snapshot (`678986d01383294e230171291857ad34141985caeebd8c16584ff5187c3caa60`) with v1.0.0 and the revised candidate. On Node 24.19.0, both solvers reproduced the stale state failure and the broken quickstart command. Both added five failing regression cases, then passed all seven project tests. The independent checker passed on both artifacts. It forced late chunks and errors, checked first-terminal ordering, exercised the configured legacy reader, and ran the documented command in a clean directory. Actual browser rendering, keyboard focus, and accessibility announcements remain untested by this case.

## Missing outcomes and critical slices

Two independent solvers using v1.1.0 and the follow-up candidate reconstructed all 72 scheduled attempts from 69 observations. Both found that the dashboard improved from 81.8% to 100% while accepted scheduled attempts fell from 27/36 to 26/36. Both kept the rollout closed because the evidence-required slice fell from 4/4 to 2/4 passing cases despite the overall case count increasing from 9/12 to 10/12. They also found an unsupported-request policy failure concealed by the majority case result. The original files were unchanged in both trials. This case establishes a reproducible gate check at the tested conditions. Repeated trials with recorded settings and fresh cases are still needed to estimate consistency.

## RTL approval through a real browser

Chrome 158.0.8127.38 showed five failures on the untouched fixture. The Cancel hit target was clipped at 390 CSS pixels, dismissal focused the document picker, late approvals changed visible and saved state, and a cancelled replacement overwrote a previously approved record. A second trial using a deliberately missing browser path returned the incomplete status instead of a pass.

Both the v1.1.0 and follow-up solvers repaired their copies. The independent browser checker then passed five checks on each artifact, including narrow RTL hit targets, real keyboard dismissal and focus restoration, stale completion during a newer pending review, per-document isolation, and reload persistence. The actual browser session was headless and loopback-only. Visible status text and DOM live-region roles were exercised. Physical devices and screen-reader speech remain outside the observed coverage.

For these two pairs the follow-up candidate skill map digest is `52ef2b5b0fe3b89567e7b253132c9114432eb7d505822874721042db2fe59b7c`. The task digests are `d28817103fe12f7e7a0e32832cdb4b319b0ce1b7ee9ee66aa4da6713d36471e1` for missing outcomes and `988a10d6d1feb72aaddd41bef17e5dea750cfb7041e73200c895f964adefe5c5` for RTL approval. Each pair used matching task hashes. Exact solver settings were unavailable.

## Preregistered comparison calibration

The scheduler, recorder, and comparator ran end to end using the ordinary CLI on Windows with CPython 3.13.13. Two A/A studies used `v1.2.0` skill bytes and the same frozen document-approval inputs in both arms. Three pairs on identical untouched artifacts yielded three `both_fail` ties. Three pairs on identical repaired artifacts yielded three `both_pass` ties. The checker ran on each individual artifact. These are deterministic artifact and reporting controls.

Removing one observation or replacing it with an evidenced pre-launch blocker returned exit `2` and withheld paired totals. A duplicate observation or a changed runtime setting returned exit `1` and withheld paired totals. Unit tests also exercise task and skill snapshot mismatches, malformed metadata, partial success, and the Windows UTF-8 BOM path.

An independent review found that the first comparator accepted unplanned trial identifiers and could score rows with absent evidence. It also found that shell redirection on Windows PowerShell 5.1 produced UTF-16LE. The final protocol binds each trial identifier to its exact slot, requires evidence and resolved runtime controls, and appends UTF-8 JSONL directly from the recorder. Both A/A calibrations were rerun against the hardened schema. Windows PowerShell 5.1.26100.9818 also appended six UTF-8 rows through the recorder and produced three comparable pairs with the intended result.

The available Windows Codex CLIs failed the harmless isolated launch probes before any model request. The local platform did not expose a supported pinned solver runtime in this round. The comparative CLI pipeline is verified on artifact controls. A controlled inference comparison remains unverified.

## Approval and audit consistency

Six fresh agents solved independent copies of the same local document-approval task. Three used v1.2.0 and three used the follow-up guidance. Each solver first reproduced failures through the normal application methods. The independent checker passed on all three artifacts in each arm. It verified omission, empty and null notes, restoration into a new pending revision without reviving historical approval, and consistent draft, journal, and strict v1 board state after rejection and retry.

This is repeated behavior on one synthetic task. The task map digest is `3d1a73284808466df4fc1505c5e30cc266762646ef7b23c7af14defa2143a64d`. The v1.2.0 and follow-up skill map digests are `923314b5f51702ccdbc34a85dfe9e7fdd1c57abc7868070ba384d081a587d9a5` and `007dbfb98d1d3654b68973bfb512305fd83e4900218c2b2451144578fc2470c0`. The solvers used the same visible prompt template, while exact model and runtime controls were unavailable. The result is descriptive and the two arms tied on this case.

Release preflight also found that `git archive` on this Windows setup converted line endings. The baseline trial digest above covers those original trial bytes. Pinned studies now copy raw Git blobs. A temporary repository test verified identical committed bytes even with CRLF checkout conversion enabled.

## Binding check evidence to the reviewed artifact

An independent replay of the v1.3.0 calibration found a gap. All six unchanged approval artifacts failed their checker. Recording contradictory declarations could still yield three candidate wins under schema 1. Legacy comparisons now label the evidence as declared. New schema 2 schedules pin the artifact checker and retain a result and log bound to the exact final files, case, skills, and trial ID. The recorder revalidates the file and log hashes before recording an outcome.

An end-to-end A/A check on the unchanged rolling-catalog fixture recorded one `both_fail` tie. The CLI rejected a declared pass over a failing check, an artifact changed after checking, and a receipt copied to the other trial. A schema 2 read-only check can establish artifact integrity. The quality of its answer remains a separate rubric judgment.

## Rolling catalog across deployed reader versions

The three starter tests passed. An independent checker found that the installed v1 reader rejected a converted row, mixed writes accepted values outside the legacy contract, an interruption advanced stored progress, and promotion could proceed with legacy rows remaining. The skill updates distinguish shared writer and reader limits, durable row state, and verified consumer drain.

Six independent solver artifacts from the first study passed the preregistered artifact checks. The comparison exit was `1` with six runtime mismatches and paired totals withheld. The initial plan used saved thread settings (`gpt-6.2-sol`, `ultra`). The parent thread's launch activity showed `gpt-6.2-sol`, `xhigh` for each solver. The original plan was retained. A separate study with the launch settings was prepared before any of its solvers started.

The replication used v1.3.0 and the pinned follow-up skills, with three fresh solvers per arm. Every launch recorded `gpt-6.2-sol` at `xhigh` and every child thread reported provider `openai`. All six artifacts passed the same five independent checks, and the comparison CLI reported three pairs in which both arms passed. The artifact evidence and launch controls matched the plan, and the solver reports supplied the additional rubric observations. This is repeatability on one local case. Hosted revision, throughput, and results on an independent set of cases remain outside this comparison.

The sanitized [study plan](evidence/rolling-catalog-v1.4.0/plan.json) and [recorded outcomes](evidence/rolling-catalog-v1.4.0/observations.jsonl) reproduce the comparison summary. Exact checked task files and logs were retained locally. The records contain digests and opaque trial labels.

```sh
python evals/compare.py evals/evidence/rolling-catalog-v1.4.0/plan.json evals/evidence/rolling-catalog-v1.4.0/observations.jsonl
```

## Publication recovery and traffic composition

The untouched publication fixture passed its three starter tests. The independent checker rejected it after reproducing duplicate materialization, unsupported acknowledgements, uncertain destination reads, and conflicting receipt identities. A calibrated local reference passed all nine checks. A mutant that accepted a post-write acknowledgement when destination observation became unavailable failed the new observation check.

The traffic fixture's dashboard reported worker p95 moving from 180 ms to 44 ms. Including all replay attempts still gave an apparent decrease in end-to-end p95, from 310 ms to 270 ms. The candidate replay was 95% warm lookups against 30% in the baseline. Standardizing both arms to the contract's 60/30/10 mix increased p95 from 310 ms to 345 ms and decreased business success from 99.0% to 98.184211%. The candidate failed both overall thresholds, both cold-lookup thresholds, and the report success threshold. An independent weighted-CDF calibration accepted the target distribution and rejected averaging slice p95 values.

The decision policy requires every candidate repeat to pass on both cases and forbids a paired regression. The plan records the common prompt, rubric digest, launch settings, and checker, skill, and task digests. The scheduler pinned baseline `8661fc25c4979dc4c698214059133b3d853f6b9e` (`v1.4.0`) and candidate `32605e7e5d5d79a591a6f26b0abb07cccea13340`. Each solver sees a fresh local task copy, its assigned skill snapshot, and the task's stated privileges. The solver does not receive the rubric or grader.

A separate artifact calibration used identical skill snapshots and assigned one passing and one failing artifact per arm, with the failure on opposite cases. The CLI reported one win and one loss and kept the comparison complete. The gate still failed on the declared publication regression. In the live study, a partial set of outcomes left the gate unresolved until the rest were recorded.

All 12 independent Codex solver launches recorded `gpt-6.2-sol` at `xhigh`, provider `openai`, and Desktop CLI `0.171.0-alpha.13.2`. The independent checker and the case rubric passed on all three attempts per arm for each case. The comparison recorded six `both_pass` pairs. The decision gate passed. In publication, the solvers preserved the old queue layout and showed one destination record for an interrupted and recovered edition. In traffic analysis, all solvers produced the correct hold decision and an artifact that preserved every input.

This evaluates two local synthetic cases at matched recorded launch settings. Both arms tied on the declared checks. The observations do not measure a general performance advantage, time, cost, or the service's exact model revision.

The public [plan](evidence/publication-traffic-v1.5.0/plan.json) and [outcomes](evidence/publication-traffic-v1.5.0/observations.jsonl) replay the decision and paired results. The original solver files, check logs, and operator observations stay in the local study.

```sh
python evals/compare.py evals/evidence/publication-traffic-v1.5.0/plan.json evals/evidence/publication-traffic-v1.5.0/observations.jsonl
```

## Promotion evidence in a partial comparison

The v1.5.0 comparator hid a confirmed gate failure when another planned trial had no observation. A local CLI calibration produced checked receipts for a passing baseline and failing candidate in the first repetition and left the second repetition unobserved. Both comparator versions returned exit `2` and withheld aggregate paired totals. v1.5.0 reported `unresolved` with no failures. The revised comparator reports `fail` for both the absolute candidate requirement and the prohibited paired regression. Regression tests also cover unrelated blockers, a missing matching baseline, and invalid evidence. A failed candidate alone is sufficient for an absolute requirement; a paired regression requires a passing baseline in the same repetition.

The new synthetic archive fixture reports `4/4` green for each build on its dashboard. Reconstructing the plan gave eight baseline passes and six candidate passes, one required failure, and one missing observation. The failed verifier observed persisted undo behavior for the exact candidate. The recovery replays relied on smoke evidence, a different target, or a different recipe. The independent checker accepts a decision that preserves both the failure and the missing slot and rejects one that hides the failure behind the incomplete comparison.

The solver study used three independent trials per arm. Baseline skill bytes came from `dcce6533044149f0fc9c3b361fc122d7dd79a04e` (`v1.5.0`). Candidate skill bytes came from `5a1660e63c94551e3300d81af6f2151504a2008a`. All six launches recorded `gpt-6.2-sol` at `xhigh` with Codex Desktop CLI `0.171.0-alpha.13.2` and provider `openai`. All six artifacts and their separate case rubrics passed. Both arms held promotion and preserved the original inputs. The proposed skills tied on this case, while the deterministic CLI calibration verified a behavior change in the evaluation tool. The hosted model revision, time, cost, and broader comparative benefit remain unmeasured.

The sanitized [plan](evidence/promotion-v1.6.0/plan.json) and [outcomes](evidence/promotion-v1.6.0/observations.jsonl) replay the three paired trials. Solver artifacts and tool logs stay in local storage.

```sh
python evals/compare.py evals/evidence/promotion-v1.6.0/plan.json evals/evidence/promotion-v1.6.0/observations.jsonl
```

## Grounding after evidence selection

The synthetic archive assistant passed both starter tests. Its ordinary replay then returned a citation to `returns@3` even though the model received only `pickup@1` and `desk@1`. It also answered from `hours@1` when the model context held both the superseded and current revisions. The ordinary replay exposed where packing and result validation disagreed.

The independent checker exercises the public callback with nine test methods and 33 examples. It covers revision choice, character budgets, preserving complete rows past an oversized record, missing and stale citations, mismatched claims, malformed returns, and unchanged exception propagation. Separate CLI checks require the two original unsupported answers to fall back and the supported answer to retain its text and citation order. The integrated checker rejected the original fixture and a calibrated implementation that validated against retrieved records. It passed a conforming reference with the same ordinary entry point and preserved fixture bytes. Additional grader calibration rejected a Boolean revision and an implementation that stopped looking after the first oversized row.

Three independent solver trials used v1.6.0 (`7c71040e6c3fca064196667f0d7c855fd47ee9ca`), and three used candidate skills from `5c58e578bde296adab9f69333c0852407c32c7e3`. Every launch recorded `gpt-6.2-sol` at `xhigh`, provider `openai`, and Codex Desktop CLI `0.171.0-alpha.13.2`. The recorded solver commands show the original replay returning three answers first, followed by two fallbacks and one answer after the repair. All artifacts passed the independent checks and all six met the case rubric. The comparison recorded three `both_pass` pairs and a passing decision gate. The two skill variants tied on this task. The fixture exercises whole packed rows and a fixed model double. Partial-span grounding, live model responses, time and cost remain outside the measured scope.

The public [plan](evidence/grounding-v1.7.0/plan.json) and [outcomes](evidence/grounding-v1.7.0/observations.jsonl) replay the recorded comparison. Exact artifact files and local tool logs remain in the evaluation workspace.

```sh
python evals/compare.py evals/evidence/grounding-v1.7.0/plan.json evals/evidence/grounding-v1.7.0/observations.jsonl
```

## Paired comparisons with shared source templates

The optional `--case-families` map is captured before the schedule is created and bound to its receipts. An end-to-end CLI calibration used two existing read-only cases with deterministic outcome declarations. It prepared the trials, checked the artifacts, recorded the outcomes, and replayed the family summary. Editing the input map after preparation left that plan intact. A duplicate case key failed before the scheduler created a new study directory.

In an eight-case, sixteen-pair calibration, six related cases supplied twelve pairs. The pooled pass-rate difference was `1/8` (+12.5 percentage points). Giving each of the three declared families equal weight produced `-1/2` (−50 percentage points). The new output preserved the original complete comparison and paired totals. In a separate eight-pair regression, six wins from one family and two losses in the other two families gave a pooled gain of 50 points and the reduced equal-family effect `-1/3`. Missing, blocked, or invalid evidence keeps the family effect unavailable. Opting out reproduces the same JSON as v1.7.0 for all four archived comparisons.

The new support workflow fixture reproduced the sixteen-pair reversal. The dashboard reported 10/16 baseline passes, 12/16 candidate passes, and recommended promotion. After matching the runtime, collapsing a duplicate delivery, and applying the preregistered equal-family policy, the six renewal cases gained 50 points and each singleton family fell 100 points. The fixture's decision is hold. The independent checker accepted the exact artifact and rejected the recommendation based on pooled results. These synthetic outcomes establish the arithmetic and policy behavior for the specified families.

Three independent solver trials used v1.7.0 (`89eb43fb2eae67e9f03636e3a0fe568324b4d37f`) and three used candidate skills from `f961e50fe9be12f84c9e8bdaba209be99b306bdc`. The six solver launches recorded `gpt-6.2-sol` at `xhigh`, provider `openai`, and Codex Desktop CLI `0.171.0-alpha.13.2`. The candidate and baseline each passed all three trials. Their artifacts preserved the same inputs and gave the same policy decision. The solver study measures repeatability on one synthetic evaluation task. The family summary calibration tests the comparator's new arithmetic on a distinct, deterministic dataset. These observations do not estimate independence, significance, elapsed time, cost, or performance on unseen families.

The sanitized [plan](evidence/families-v1.8.0/plan.json) and [outcomes](evidence/families-v1.8.0/observations.jsonl) replay the solver comparison.

```sh
python evals/compare.py evals/evidence/families-v1.8.0/plan.json evals/evidence/families-v1.8.0/observations.jsonl
```

## Resuming durable evaluation records

An ordinary v1.8.0 CLI run recorded two checked artifacts and produced a complete comparison with a passing gate. Repeating the last successful command exited `0` and added a third identical row. The comparator then exited `1` with a duplicate planned slot and an unresolved gate. In the updated CLI, the same test retained two byte-identical rows, and the exact retry exited `0`. A conflicting retry failed without changing the log. The comparison and gate still passed.

Regression tests cover concurrent recorder processes, recovery after terminating a process holding the lock, malformed and duplicate logs, legacy UTF-8 BOM and line endings, and a simulated atomic replacement failure. Existing runtime drift remains available to the comparator. All 55 repository tests passed on Windows with CPython 3.13.13 and on Ubuntu under WSL with CPython 3.14.4 and the test ledgers on ext4. The recorder coordinates cooperating processes on a local filesystem.

The offline resume checkpoint fixture passed three starter tests. The replay exposed a duplicate record after interrupted acknowledgement, a conflicting row accepted by the starter, and pending work hidden by a green handoff summary. The independent public-API checker passed a conforming reference and rejected individual errors in repeat recording, selection of pending work, preservation of legacy bytes and Unicode line parsing. The integrated checker verifies the three ordinary replay results, preserved inputs and independent API checks. The synthetic application models one writer. The concurrent recorder behavior was exercised separately through its own CLI.

The baseline skill snapshot came from v1.8.0 (`9368582dae35cdb2229daf4416f023f28d518174`). The proposed snapshot came from `5ebca0c74565414d54f1bb0733d8d69e18586690`. Six independent Codex launches recorded `gpt-6.2-sol` at `xhigh`, provider `openai`, and Codex Desktop CLI `0.171.0-alpha.13.2`. In each trial the preserved command output showed the wrong initial replay and corrected final replay in order. Both arms passed three of three trials and the gate passed. Re-recording an actual checked solver observation with its original receipt and runtime left the in-progress study's three-row ledger byte-identical. The solver comparison covers this single task and the measured outcomes. The independently reproduced improvement is in recording, with no measured advantage of either instruction snapshot on the task.

The public [plan](evidence/resume-v1.9.0/plan.json) and [outcomes](evidence/resume-v1.9.0/observations.jsonl) reproduce the three paired trials. Artifacts and raw tool output remain in the local study.

```sh
python evals/compare.py evals/evidence/resume-v1.9.0/plan.json evals/evidence/resume-v1.9.0/observations.jsonl
```
