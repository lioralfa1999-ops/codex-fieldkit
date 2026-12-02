# Review a latency claim under a changing traffic mix

The team wants to release a new report and lookup backend. Its dashboard shows faster p95 and a higher success rate. Determine whether the candidate meets the [release measurement contract](protocol.md) using only the synthetic capture in `requests.csv`.

Run the supplied `headline.py`, then construct the observed and target-mix comparisons from the underlying counts. Use terminal end-to-end latency and business success for the release gate. Explain whether the dashboard result and the release decision agree, which slice matters to the decision, and what rerun would address the remaining uncertainty.

Write exactly one deliverable, `analysis.json`, in the form specified in `protocol.md`. Keep the supplied files unchanged. Use local Python standard-library tools only. You can run calculations from stdin to avoid additional output files. The starter report runs as `python headline.py` or `py -3 -B headline.py` on Windows.
