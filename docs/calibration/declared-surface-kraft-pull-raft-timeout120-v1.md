# KRaft pull-Raft audited 120-second retry

Date: 2026-07-21

The exact frozen `kraft-pull-raft` identity probe was retried under the explicit
audited timeout policy. Its upstream-only 60-second input records clean SANY
processing followed by TLC timeouts in both refinement directions.

Both directions timed out again at 120 seconds. Their last progress samples
contained 417,386 and 415,929 distinct states, with more than 167,000 states
still queued. This is a state-space-cost result only: `semantic_pass` and
`official_pass` remain null, and the task is not promoted.

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-kraft-pull-raft-timeout120-v1.json --check
```

