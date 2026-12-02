# Prompt-only experiment protocol

The release decision is whether to switch prompts on `cedar@7` with retrieval snapshot `kb-43`, sampling setting `0.2`, and grader `review-1`. We want to know whether `support-v2` gives more useful classifications and changes response latency for fresh requests. The unit of analysis is a distinct support conversation. Use the same held-out cases for both prompts.

The `development` split was available to prompt authors. A single conversation can have more than one example ID when the dataset contains another message or language variant. `source_conversation` records that lineage. `network_mode` is fixed to `offline` for the fixture export. The CSV records completion attempts, including cached responses.
