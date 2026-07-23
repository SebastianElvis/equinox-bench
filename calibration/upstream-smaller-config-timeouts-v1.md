# Exact upstream smaller-configuration probes

Two committed timeout tasks have a strictly smaller finite configuration in
the same pinned upstream artifact. The benchmark did not alter any constant
assignment:

- `snapshot-isolation-key-value-store` uses upstream
  [`MCKVSSafetySmall.cfg`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/KeyValueStore/MCKVSSafetySmall.cfg),
  reducing `Key` from three elements to two while retaining two values and
  three transactions.
- `practical-smr-multipaxos` uses upstream
  [`MultiPaxos_MC_small.cfg`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/MultiPaxos-SMR/MultiPaxos_MC_small.cfg),
  reducing `Writes` from two elements to one while retaining three replicas
  and one read.

Both exact identity probes remained SANY-clean bidirectional timeouts at the
normal 60-second per-direction limit. Snapshot Isolation reached at least
450,281 generated / 70,157 distinct states; MultiPaxos-SMR reached at least
144,016 generated / 59,749 distinct states. These results therefore remain
diagnostic-only and are eligible for the separately audited 120-second retry;
neither is semantic gold at this milestone.

Reproduce the frozen reports with:

```shell
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-upstream-small-snapshot-v1.json \
  --frozen-input registry/upstream-smaller-config-audit-v1.json \
  --frozen-task-id snapshot-isolation-key-value-store --probe-count 1 \
  --probe-version upstream-exact-smaller-config-v1 \
  --audited-config-binding-retry

uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-upstream-small-multipaxos-v1.json \
  --frozen-input registry/upstream-smaller-config-audit-v1.json \
  --frozen-task-id practical-smr-multipaxos --probe-count 1 \
  --probe-version upstream-exact-smaller-config-v1 \
  --audited-config-binding-retry
```
