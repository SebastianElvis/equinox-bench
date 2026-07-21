# Kafka KRaft replication contended 120-second observation

Date: 2026-07-21

The exact frozen `kafka-replication-kraft-v3-5` identity probe was run under the
explicit audited timeout policy, but other 8-CPU semantic-probe containers were
active on the same host. The report therefore records
`host_resource_attestation.serialized = false` and
`classification_authoritative = false`.

Both directions timed out at 120 seconds, after finding 366,363 and 344,051
distinct states. Because the run was resource-contended, these observations
must not classify the task and are not eligible for promotion. A serialized
rerun is required; `semantic_pass` and `official_pass` remain null.

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-kafka-kraft-replication-timeout120-v1.json \
  --check
```

