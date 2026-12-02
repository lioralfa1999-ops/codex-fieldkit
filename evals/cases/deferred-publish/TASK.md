# Recover local publication after an uncertain result

A local report exporter can lose the acknowledgement from its simulated destination. An operator reopened the saved queue and reran a pending job, then found two materialized copies. Other jobs appeared published even though the destination contained no record.

Repair the publisher through its ordinary methods and add regression coverage. Follow the [publication contract](contract.md) for destination evidence, interrupted writes, stable job identity, and the older queue layout. Show an interrupted attempt and what the destination actually contains after recovery. Keep the public method signatures and the destination simulator unchanged. All data is synthetic and the exercise uses only the Python standard library in this directory.
