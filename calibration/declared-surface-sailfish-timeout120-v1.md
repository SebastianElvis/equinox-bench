# Sailfish audited 120-second retry

Date: 2026-07-21

The exact frozen `sailfish-dag-consensus-checker` identity probe was retried
under the explicit audited timeout policy. Its input was the previously frozen
60-second report, where both refinement directions reached TLC after clean SANY
processing. The default probe budget remains 60 seconds; this retry records its
opt-in policy and is capped at 120 seconds per direction.

Both directions timed out again. At their last progress samples they had found
312,640 and 314,587 distinct states, respectively, with more than 226,000 states
still queued. The result is therefore a bounded state-space-cost observation,
not a semantic pass or failure. `semantic_pass` and `official_pass` remain null,
and the task is not eligible for gold promotion from this result.

The frozen report can be validated without rerunning TLC:

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-sailfish-timeout120-v1.json --check
```

