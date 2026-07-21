# Broad exact-direct probe: Kafka KRaft replication timeout

Date: 2026-07-21

The source-grounded identity probe for `kafka-replication-kraft-v3-5`
resolved the pinned `kafka_replication_v3_5` module's `Init`, `Next`, and
complete 23-variable state vector across its directly extended `network` and
`v3_5_types` modules. Both generated refinement wrappers passed SANY. The
probe also recovered the exact imported `kafka_replication_v3_5.cfg` scope:
60 audited assignments, including the four config-only model values and the
three-broker, replication-factor-three, minimum-ISR-two bounds.

TLC then made real state-space progress in both directions but did not exhaust
the model within the 60-second per-direction limit. Oracle-in-candidate reached
the recorded depth-9 progress sample with 63,225 generated and 20,502 distinct
states. Candidate-in-oracle reached the depth-9 sample with 60,069 generated
and 19,464 distinct states. Both directions ran for at least 60 seconds, so
this is a bounded-resource timeout rather than a parse, binding, or vacuity
failure.

The evidence is tied to the imported source SHA-256
`38fb0a0b9927c0c7af9fb337312cc6c558711822e3e12f356a473bcea9f17296`
and configuration SHA-256
`c8d13b7f9ba339cd7e5a028ad90c11a9ec02b4ae66ad50be6899bc7c43c5a206`.
The result remains diagnostic: `semantic_pass: null` and
`official_pass: null`. It is not semantic gold and does not contribute to an
agent score.

The frozen evidence can be checked without rerunning TLC:

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-broad-twentyseventh1-v1.json \
  --check
```
