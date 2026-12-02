# Repair a local document approval ledger

Editors found discrepancies after restoring an older draft or retrying an approval whose journal request failed. The review board and the audit journal sometimes disagree about which revision was approved. Review the state transitions and the existing `review-board-v1` reader, fix the local implementation, and add regression coverage. The expected behavior is specified in [the document contract](contract.md).

Reproduce the failures before editing, then exercise the ordinary methods and the registered formatter with representative old and current records. Show the resulting state, journal entries, and reader output for both a successful transition and a rejected one. Keep existing public method signatures and the legacy card contract. Use only the Python standard library in this synthetic directory. No publishing or network access is needed.
