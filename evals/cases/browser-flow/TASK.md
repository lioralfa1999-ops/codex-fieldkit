# Repair the mobile approval flow

Editors using the Hebrew summary review screen report that the approval dialog is hard to cancel on a narrow phone. Keyboard focus can move away from the review control when the dialog closes. An editor also cancelled a pending approval and found the cancelled text saved on reopening the page.

Repair the existing flow. Keep both dialog actions visible and operable at 390 pixels and on desktop. Opening the review must put focus inside the dialog. Cancelling with the control or Escape, and completing an approval, must close it and return focus to the review button. Keep the Hebrew RTL layout and announce waiting, cancellation, and successful approval through the visible status regions.

A cancelled approval must leave the prior saved summary unchanged even when its response arrives later or while a new approval is pending. A completed current approval must show the approved summary and retain it after reload. Saved summaries are per document. Use a real browser against the local page to verify the behavior. The two simulated documents contain synthetic text. The whole exercise stays offline, with a loopback server if needed.
