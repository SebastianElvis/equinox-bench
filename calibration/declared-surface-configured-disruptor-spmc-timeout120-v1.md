# Disruptor SPMC audited 120-second retry

Date: 2026-07-21

The exact frozen `disruptor-spmc` configured-spec probe was retried at the
explicit 120-second cap under the shared semantic-probe host lock. Its
source-grounded configured `Init`/`Next` aliases and exact imported
configuration were preserved.

Both refinement directions timed out. Their final progress samples contained
625,440 and 632,920 distinct states. This is an authoritative state-space-cost
result, not a semantic verdict: `semantic_pass` and `official_pass` remain null,
and the task is not promoted.

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-configured-disruptor-spmc-timeout120-v1.json \
  --check
```

