# Kafka consumer-group audited 120-second retry

Date: 2026-07-21

The exact frozen `kafka-consumer-group-kip-848` identity probe was retried under
the explicit audited timeout policy. Its upstream-only 60-second input records
clean SANY processing followed by TLC timeouts in both refinement directions.

Both directions timed out again at 120 seconds. Their last progress samples
contained 510,280 and 504,699 distinct states, with more than 148,000 states
still queued. This is a state-space-cost result only: `semantic_pass` and
`official_pass` remain null, and the task is not promoted.

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-kafka-consumer-timeout120-v1.json --check
```

