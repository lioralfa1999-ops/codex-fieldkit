---
name: fieldkit-interface-qa
description: Exercise web or app interface changes for responsive layout, keyboard access, accessibility, and functional regressions. Use for UI acceptance checks, mobile or RTL bugs, and verification of an interaction the user can see or perform.
---

# Interface QA

## Choose the checks

Identify the changed screen or component, its normal entry point, and the action the user must be able to complete. Locate existing tests, product requirements, and supported browsers, devices, locales, or assistive technology. Examine the current diff when available.

Use those sources and earlier answers before asking about a gap that would change coverage or the fix. For example, ask “Which device and browser must support checkout?” or “Where should keyboard focus move when Save closes the dialog?” Continue checks that have a clear expected result. For a low-risk gap, state a reversible assumption such as using the project's default browser. Apply the answer to the coverage or expected behavior and verify it through the interface.

- For a small visual change, check the affected view and its nearest shared layout at the relevant widths.
- For an interaction change, cover the main path, the state most likely to break, and the closest existing flow.
- For a requested review, make a coverage list from the requested surfaces. Record untested combinations separately.

Use an existing preview, test account, and disposable data when available. Start development servers or use installed browser tools within the task's scope. Keep tests that create or change records in an authorized test environment.

Decide which observations the result needs before starting. For example, a clipped control needs a viewport and hit-target check. A broken save also needs the resulting value after a reload.

## Reproduce in the actual interface

Before patching a regression, capture a short reproduction with the route, starting state, action, visible result, and viewport or device. Run the same steps after the change.

1. Start from the route and entry point a user normally uses. Check the affected transition and final state. For saves, reload or reopen and confirm the value. For asynchronous actions, verify that a stale completion cannot replace the current selection.
2. At the relevant narrow and wide widths, check usable controls, reading order, overflow, scroll containers, and overlap from sticky UI, modals, or the on-screen keyboard where available. Resize across a breakpoint when the defect depends on a layout transition.
3. Use keyboard navigation on affected controls. Check visible focus, logical order, activation, and focus return after closing a dialog. Inspect accessible names, roles, and states for the changed interaction. An automated accessibility scan can supplement these checks.
4. For RTL or localization changes, exercise the actual locale. Check input direction, punctuation around mixed-direction content, label clipping, and the position of controls with directional meaning. Record the real device or emulator used when reporting device-specific behavior.
5. Verify likely alternate states only where relevant, such as error, empty, loading, long content, zoom, or reduced motion. Select states that could interfere with the user's task.

For a streamed interaction, exercise partial output, cancellation, retry, completion, and a late chunk or error from a superseded request. When available, use a deterministic local stream to drive the ordering through the interface. Verify that the active result stays visible, controls recover, and accessibility status and focus reflect meaningful transitions without announcing every chunk.

When cancellation can overlap a replacement action, start and cancel one request, start another, then release the old completion while the new one is pending. Observe the active dialog, focus, visible status, and saved data together. Complete the current request and reopen through the normal reader to verify what persisted. A DOM live-region check supports the visible status and role claim. Record assistive-technology coverage separately when it matters to acceptance.

### Capture an observation that proves the outcome

| Concern | Evidence |
| --- | --- |
| A button is hidden or obstructed | Its hit target receives input and the next step visibly opens. |
| A mobile layout clips content | The relevant content and primary action fit or scroll into view at the recorded width. |
| A form submits successfully | The intended state appears and persists across reload when persistence is required. |
| A keyboard user is trapped | Focus moves through controls and returns to the expected element after dismissal. |
| A locale-specific change regressed | The requested locale completes the same flow with meaningful labels, direction, and values. |

When reporting accessibility issues, identify who is affected and the interaction they cannot complete. Include the relevant focus target or accessibility property and a repeatable step.

## Fix, report, and stop

When a fix is in scope, make the smallest change that restores the affected behavior. Rerun the reproduction and nearby flows. When asked to review, produce findings with their impact, reproduction, and evidence.

Report the route and steps, expected and observed behavior, browser or app version, viewport or device, and relevant logs or screenshots. Screenshots support visible layout findings. Use an interaction trace or observed state change for behavior claims.

If the UI cannot run, inspect the code and execute available component or static checks. Record which runtime observations remain unverified. Treat simulated viewports as evidence for the tested browser and width.

Finish when the scoped acceptance checks and adjacent regressions have been evaluated. List uncovered conditions that matter to the requested change.
