# Poison-apple queue audited 120-second retry

Date: 2026-07-21

The exact frozen `poison-apple-blocking-queue` identity probe was retried under
the explicit audited timeout policy. Its upstream-only 60-second input records
clean SANY processing followed by TLC timeouts in both refinement directions.

Both directions timed out again at 120 seconds. Their last progress samples
contained 6,436,302 and 6,518,951 distinct states, with more than 4.79 million
states still queued. This is a state-space-cost result only: `semantic_pass`
and `official_pass` remain null, and the task is not promoted.

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-poison-apple-timeout120-v1.json --check
```

