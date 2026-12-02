# Keep the catalog compatible during its rolling upgrade

The checkout uses local synthetic catalog data. Existing readers remain deployed while newer writers and readers roll out. The starter tests pass, but the legacy reader rejects some new exports. A migration interrupted in the middle of the catalog can also leave an old record behind after a restart.

Find and fix the issues through `Catalog` and the existing readers. Use the [catalog contract](contract.md) to reproduce the drift and verify both versions across a new write, an interrupted migration and restart, and the change of the default export format. Include regression tests with observed legacy and modern reader results. Preserve the public method signatures and the reader implementations. Use only the Python standard library and synthetic data in this directory.
