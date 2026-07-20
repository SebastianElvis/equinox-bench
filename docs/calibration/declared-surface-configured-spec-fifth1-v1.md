# Configured-SPECIFICATION semantic probe: fifth task

Date: 2026-07-20

`cartesi-optimistic-batch-recovery` reached the fixed 60-second TLC limit in
both candidate/oracle directions. This establishes neither semantic equality
nor inequality. The upstream-backed task remains in the scored slate for
finite-scope reduction or a task-specific bounded adapter. The report retains
`official_pass: null` and is not an agent score.

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --probe-count 1 \
  --exclude-report registry/declared-surface-configured-spec-first10-v1.json \
  --exclude-report registry/declared-surface-configured-spec-second5-v1.json \
  --exclude-report registry/declared-surface-configured-spec-third4-v1.json \
  --exclude-report registry/declared-surface-configured-spec-btree-override-v1.json \
  --exclude-report registry/declared-surface-configured-spec-percolator-alias-v1.json \
  --exclude-report registry/declared-surface-configured-spec-cosmos-alias-v1.json \
  --exclude-report registry/declared-surface-configured-spec-fourth4-v1.json \
  --audited-configured-spec-alias-retry \
  --audited-config-binding-retry \
  --probe-version declared-surface-configured-spec-fifth1-v1 \
  --output registry/declared-surface-configured-spec-fifth1-v1.json
```
