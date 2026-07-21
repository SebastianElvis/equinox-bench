# Broad exact-direct probe: Kafka KIP-848 timeout

Date: 2026-07-21

The source-grounded identity probe for `kafka-consumer-group-kip-848`
resolved the pinned `consumer_group_protocol_kip_848_v2` module's `Init`,
`Next`, and complete 14-variable state vector. Both generated refinement
wrappers passed SANY. The probe also recovered the exact imported
`consumer_group_protocol_kip_848_v2.cfg` scope, including the two model-value
constants and two state variables exported by `network`.

TLC then made real state-space progress in both directions but did not exhaust
the model within the 60-second per-direction limit. Oracle-in-candidate reached
the recorded depth-11 progress sample with 66,074 generated and 30,093 distinct
states. Candidate-in-oracle reached the depth-12 sample with 69,886 generated
and 31,968 distinct states. Both directions ran for at least 60 seconds, so this
is a bounded-resource timeout rather than a parse, binding, or vacuity failure.

The evidence is tied to the imported source SHA-256
`d3a25bf417c4ffddddeea9927c36f62f238effd868c4c4820ef9e9ddaae0007a`
and configuration SHA-256
`5839f6ff3cccb65b609edf00c06b001ba8e5474ace1f5214fdfa417945b853e2`.
The result remains diagnostic: `semantic_pass: null` and
`official_pass: null`. It is not semantic gold and does not contribute to an
agent score.

The frozen evidence can be checked without rerunning TLC:

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-broad-twentyfifth1-v1.json \
  --check
```
