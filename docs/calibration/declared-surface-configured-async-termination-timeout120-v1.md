# Asynchronous termination audited 120-second retry

Date: 2026-07-21

The exact frozen `asynchronous-termination-abstraction` configured-spec probe
was retried at the explicit 120-second cap under the shared semantic-probe host
lock. Its source-grounded configured `Init`/`Next` aliases and exact imported
configuration were preserved.

Both refinement directions timed out. Their final progress samples contained
2,049,731 and 2,032,438 distinct states, with more than 187,000 states queued.
This is an authoritative state-space-cost result, not a semantic verdict:
`semantic_pass` and `official_pass` remain null, and the task is not promoted.

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output \
  registry/declared-surface-configured-async-termination-timeout120-v1.json \
  --check
```

