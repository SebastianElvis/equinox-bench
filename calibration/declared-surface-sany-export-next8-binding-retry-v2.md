# Audited AP config-environment retry

Date: 2026-07-20

## Scope

This retry targets the six configuration failures from
`declared-surface-sany-export-next8-v2`. It copies only exact, source-audited
configuration RHS operator definitions and their dependency closure into the
semantic wrapper; it does not replace those definitions with unconstrained
model values.

## Results

| Task | Classification | Oracle → candidate | Candidate → oracle |
|---|---|---|---|
| `cigarette-smokers-synchronization` | pass | 21 / 6 / depth 2 | 21 / 6 / depth 2 |
| `distributed-spanning-tree` | pass | 396 / 26 / depth 9 | 396 / 26 / depth 9 |
| `parallel-misra-reachability` | pass | 6,868 / 2,094 / depth 24 | 6,868 / 2,094 / depth 24 |
| `disruptor-spmc-apalache` | infrastructure | malformed imported TLC config line | same |
| `one-communication-step-consensus` | timeout | exceeded 60 s | exceeded 60 s |
| `disruptor-mpmc-apalache` | infrastructure | malformed imported TLC config line | same |

The three bidirectional identity passes are eligible for deterministic
contract promotion. The consensus timeout establishes neither equality nor
inequality. Both Disruptor AP configurations reach TLC but are rejected at
line 8 with the same parser error; these remain infrastructure cases.

All records retain `official_pass: null`. This diagnostic does not assess
agent performance or the complete mandatory gate suite.

## Reproduction

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --frozen-input registry/declared-surface-sany-export-next8-v2.json \
  --frozen-task-id cigarette-smokers-synchronization \
  --frozen-task-id distributed-spanning-tree \
  --frozen-task-id parallel-misra-reachability \
  --frozen-task-id disruptor-spmc-apalache \
  --frozen-task-id one-communication-step-consensus \
  --frozen-task-id disruptor-mpmc-apalache \
  --audited-config-binding-retry \
  --probe-count 6 \
  --probe-version declared-surface-sany-export-next8-binding-retry-v2 \
  --output registry/declared-surface-sany-export-next8-binding-retry-v2.json
```
