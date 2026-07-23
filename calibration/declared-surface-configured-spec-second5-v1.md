# Configured-SPECIFICATION semantic probe: second five

Date: 2026-07-20

## Results

The second configured-specification batch was deliberately split before a
sixth task whose imported config requires a different audited override mode.
The first five produced one bidirectional pass, three timeouts, and one
infrastructure result:

| Task | Classification | Result per direction |
|---|---|---|
| `safra-asynchronous-termination` | infrastructure | checker returned no semantic verdict |
| `bosco-one-step-core` | timeout | exceeded 60 s |
| `disruptor-mpmc` | timeout | exceeded 60 s |
| `two-phase-commit-protocol` | pass | 1,434 generated / 288 distinct / depth 11 |
| `herlihy-wing-prophecy-queue` | timeout | exceeded 60 s |

Two-phase commit is eligible for deterministic promotion. The timeouts
establish neither equality nor inequality. Safra's wrappers were constructed
from exact configured `Spec`, `Init`, and `Next` evidence, but the semantic
checker returned neither direction payload; it remains infrastructure.

There are no semantic mismatches. Every record retains `official_pass: null`.

## Reproduction

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --probe-count 5 \
  --exclude-report registry/declared-surface-configured-spec-first10-v1.json \
  --audited-configured-spec-alias-retry \
  --audited-config-binding-retry \
  --probe-version declared-surface-configured-spec-second5-v1 \
  --output registry/declared-surface-configured-spec-second5-v1.json
```
