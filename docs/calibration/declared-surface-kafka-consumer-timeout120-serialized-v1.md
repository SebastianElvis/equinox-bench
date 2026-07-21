# Kafka consumer-group serialized 120-second retry

Date: 2026-07-21

The exact frozen `kafka-consumer-group-kip-848` identity probe was rerun under
the explicit audited timeout policy and the shared semantic-probe host lock.
The process waited for the previous owner and `docker ps` showed a single probe
container throughout its execution. The report records a positive
host-resource attestation.

Both directions timed out at 120 seconds. Their last progress samples contained
469,620 and 479,252 distinct states, with more than 141,000 states still queued.
This authoritative serialized result remains a state-space-cost observation,
not a semantic verdict: `semantic_pass` and `official_pass` remain null, and the
task is not promoted.

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output \
  registry/declared-surface-kafka-consumer-timeout120-serialized-v1.json \
  --check
```

