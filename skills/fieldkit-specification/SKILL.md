---
name: fieldkit-specification
description: Turn a software request, issue, or draft prompt into a scoped, verifiable specification. Use for ambiguous requirements, acceptance criteria, or comparing implementation options with materially different consequences.
---

# Specify the Outcome

Start with the user result and the surface where it is visible. Preserve explicit requirements and identify the assumptions required to fill gaps. If the user asks to edit a prompt, edit the prompt and deliver it in the requested format. Treat the prompt itself as source material.

## Establish a baseline

1. Identify the actor, trigger, expected result, affected surface, and consequence of failure. Read the issue, current behavior, and applicable project rules when they answer a concrete question.
2. Record constraints that change the implementation, such as supported platforms, existing data, authorization, compatibility, cost, or release sequence. Scope every project rule to its project and environment.
3. Distinguish stated requirements, current observations, and reversible assumptions. If two sources conflict, preserve the relevant scope and use the currently applicable instruction. Ask only when an unresolved choice materially changes the deliverable or what is authorized.

For a missing decision, ask about the real user consequence. “On a duplicate import, should an existing row be updated or left intact?” is concrete enough to answer. If both behaviors are viable, describe the effect of each and proceed with independent research. After the answer, update the written requirement and add a scenario that distinguishes the chosen outcome. For a low-risk reversible detail, record the assumption and continue.

## Write acceptance criteria

- For each core outcome, name a representative starting state, a user or system action, and the observable result. Use the normal entry point and compare real values or behavior.
- Where the consequence warrants it, cover already-existing records, failure and retry, asynchronous ordering, permission boundaries, or a representative accessible interaction.
- Define an explicit preservation condition when changing an existing flow. Example: after submitting an updated RSVP, a reopen shows the new RSVP and the unchanged guest identifier.
- Specify the environment for a target-dependent statement. Example: a completed upload is observable when the expected file and its contents are available in the authorized destination for the intended account.
- For performance, specify a metric, unit, scenario, comparison basis, and measurement conditions. A goal word such as “fast” becomes a threshold only if the user or project supplies a basis, or they accept a proposed target.
- For model-backed behavior, distinguish deterministic guarantees such as required fields or permissions from quality that varies across inputs. Specify representative cases, unacceptable errors, abstention or fallback behavior, and comparison conditions. Identify the decision maker for any tradeoff between quality, latency, cost, and user control.

## Keep decisions actionable

Compare a small set of viable options only if they meaningfully differ. Describe the user effect, technical dependency, migration or rollback cost, and evidence that would change the recommendation. If a decision is blocked, finish the reversible planning and present the one decision needed to progress.

Walk each criterion against one realistic flow before handing it off. Catch contradictions between the expected result, preservation constraints, and supported states. Correct the specification when evidence or a user answer resolves the inconsistency. When building is also in scope, use the resulting criteria to select checks for implementation and verification.

Deliver a short outcome statement, acceptance criteria, relevant boundaries, and any open decisions. Stop when a reviewer could tell whether the request was satisfied from a concrete result.
