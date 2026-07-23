# Bounded B-tree audited model-value override retry

Date: 2026-07-20

This retry composes configured-spec aliases with the explicit audited root
nullary model-value override mode. The imported config's exact assignments
`MISSING = missing` and `NIL = nil` are verified against unique root nullary
definitions and collision-free model-value identifiers, then applied
identically to oracle and candidate instances.

Both directions pass with 3,194,818 generated states, 374,727 distinct states,
and depth 38. The task is eligible for deterministic promotion.
`official_pass` remains null; this is finite identity evidence, not an agent
score or complete mandatory-gate result.

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --frozen-input registry/declared-surface-configured-spec-btree-unbound-v1.json \
  --frozen-task-id bounded-btree-operations \
  --probe-count 1 \
  --audited-configured-spec-alias-retry \
  --audited-nullary-model-value-override-retry \
  --probe-version declared-surface-configured-spec-btree-override-v1 \
  --output registry/declared-surface-configured-spec-btree-override-v1.json
```
