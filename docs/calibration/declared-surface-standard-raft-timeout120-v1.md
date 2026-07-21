# Standard Raft audited 120-second retry

Date: 2026-07-21

The exact frozen `standard-raft` identity probe was retried under the explicit
audited timeout policy, using only its upstream TLA+ source and imported TLC
configuration. The frozen 60-second input records clean SANY processing and TLC
timeouts in both refinement directions.

Both directions timed out again at 120 seconds. Their last progress samples
contained 733,980 and 751,120 distinct states, with more than 262,000 states
still queued. This records state-space cost only: `semantic_pass` and
`official_pass` remain null, and this result is not promoted.

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-standard-raft-timeout120-v1.json --check
```

