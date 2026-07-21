# Kafka KRaft replication serialized 120-second retry

Date: 2026-07-21

The exact frozen `kafka-replication-kraft-v3-5` identity probe was rerun under
the explicit audited timeout policy with exclusive access to the semantic-probe
container budget. `docker ps` was checked throughout and showed only this
probe's container. The report records a positive host-resource attestation.

Both directions timed out at 120 seconds. Their last progress samples contained
370,358 and 373,856 distinct states, with more than 182,000 states still queued.
This authoritative serialized result remains a state-space-cost observation,
not a semantic verdict: `semantic_pass` and `official_pass` remain null, and the
task is not promoted.

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output \
  registry/declared-surface-kafka-kraft-replication-timeout120-serialized-v1.json \
  --check
```

