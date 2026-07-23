# Bounded B-tree configured-spec infrastructure probe

Date: 2026-07-20

The configured-spec alias audit selected `bounded-btree-operations` and
recovered its exact upstream `Spec`, `Init`, and `Next` operators. Before
wrapper execution, the evaluator rejected imported config assignments for the
root-level finite operators `MISSING` and `NIL`. This is a fail-closed
`infrastructure_error`, not a semantic failure.

The report exists to isolate this task from the remaining configured-spec
batch. A distinct source-audited root-operator/model-value override is required
before retry; no broad relaxation is permitted. `official_pass` remains null.

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --probe-count 1 \
  --exclude-report registry/declared-surface-configured-spec-first10-v1.json \
  --exclude-report registry/declared-surface-configured-spec-second5-v1.json \
  --audited-configured-spec-alias-retry \
  --probe-version declared-surface-configured-spec-btree-unbound-v1 \
  --output registry/declared-surface-configured-spec-btree-unbound-v1.json
```
