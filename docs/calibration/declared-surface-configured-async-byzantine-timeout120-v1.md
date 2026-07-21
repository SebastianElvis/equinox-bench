# Asynchronous Byzantine agreement audited 120-second retry

Date: 2026-07-21

The exact frozen `asynchronous-byzantine-agreement` configured-spec probe was
retried at the explicit 120-second cap under the shared semantic-probe host
lock. Its source-grounded configured `Init`/`Next` aliases and exact imported
configuration were preserved.

Both refinement directions timed out. Their final progress samples contained
2,089,511 and 1,994,055 distinct states, with more than 358,000 states queued.
This is an authoritative state-space-cost result, not a semantic verdict:
`semantic_pass` and `official_pass` remain null, and the task is not promoted.

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output \
  registry/declared-surface-configured-async-byzantine-timeout120-v1.json \
  --check
```

