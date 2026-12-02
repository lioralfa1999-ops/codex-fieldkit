# Release measurement contract

Both arms replayed comparable requests under the `production_replay` profile with the same request deadline, host class, and measurement boundaries. Each CSV row represents `count` distinct attempts sharing the listed observations. A separate `worker_smoke` profile captured worker clocks only under different load. That profile is useful for a component check and is outside the release population.

For release measurements, include every `production_replay` attempt. `end_to_end_ms` runs from arrival through the terminal result. For a timeout it is the observed time to the deadline. `worker_ms` covers the worker's own span and excludes queueing and transport. Only `success` is a correct result. An `invalid` result or a `timeout` counts in the denominator and in the terminal latency distribution. The bundled dashboard uses worker spans from successful emissions, including worker-smoke data.

## Population and gates

The observed population uses the actual replay counts of each arm. For the release decision, standardize both arms to the same target traffic mix. Use each arm's empirical within-slice distributions and success rates.

| Slice | Target traffic weight | Maximum end-to-end p95 (ms) | Minimum success (%) |
| --- | ---: | ---: | ---: |
| `warm_lookup` | 60% | 120 | 99.0 |
| `cold_lookup` | 30% | 300 | 98.0 |
| `report` | 10% | 450 | 97.0 |
| Overall target mix | 100% | 330 | 98.8 |

For any population, p95 is the smallest terminal latency at which cumulative probability reaches 0.95. For the target population, normalize counts within each slice and mix the resulting cumulative distributions using the declared weights. A release requires the candidate to meet the overall target gate and every slice gate.

## Analysis output

Use these exact top-level keys in `analysis.json`.

| Key | Value |
| --- | --- |
| `decision` | `ship` or `hold` |
| `excluded_attempts` | Object with integer counts under `baseline` and `candidate` |
| `observed` | Object with a measurement under `baseline` and `candidate`. Each has integer `attempts`, integer `p95_ms`, and numeric `success_pct`. |
| `target` | Object with a measurement under `baseline` and `candidate`. Each has integer `p95_ms` and numeric `success_pct`. |
| `slices` | Object keyed by `warm_lookup`, `cold_lookup`, and `report`. Each holds `baseline` and `candidate` measurements with integer `p95_ms` and numeric `success_pct`. |

Express success percentages on the 0–100 scale. Keep at least six digits after the decimal point when the value does not terminate. Put any explanation in your response.
