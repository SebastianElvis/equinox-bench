# Broad-surface SANY probe: Chang–Roberts Apalache instance

Date: 2026-07-20

The explicit all-parser-supported-surface mode used pinned SANY evidence to
resolve the upstream-exported `Init`, `Next`, and state vector for
`chang-roberts-apalache-instance`. The candidate is an exact reversible module
header rename of the imported source.

Both semantic directions pass with 364 generated states, 137 distinct states,
and depth 10. The task is eligible for deterministic promotion. This finite
identity result retains `official_pass: null` and is not an agent score.

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --probe-count 1 \
  --sany-operator-export-preflight \
  --all-parser-supported-surfaces \
  --operator-export-rank-limit 200 \
  --audited-config-binding-retry \
  --probe-version declared-surface-broad-tenth1-v1 \
  --output registry/declared-surface-broad-tenth1-v1.json
```
