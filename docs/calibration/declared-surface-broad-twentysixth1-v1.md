# Broad exact-direct probe: Raft joint-consensus timeout

Date: 2026-07-21

The source-grounded identity probe for
`raft-reconfiguration-joint-consensus` resolved the pinned
`RaftWithReconfigJointConsensus` module's `Init`, `Next`, and complete
16-variable state vector. Both generated refinement wrappers passed SANY. The
probe also recovered the exact imported `RaftWithReconfigJointConsensus.cfg`
scope, including its five config-only model values and the four-server joint
consensus bounds.

TLC then made real state-space progress in both directions but did not exhaust
the model within the 60-second per-direction limit. Oracle-in-candidate reached
the recorded depth-9 progress sample with 70,197 generated and 26,374 distinct
states. Candidate-in-oracle reached the depth-9 sample with 70,584 generated
and 26,516 distinct states. Both directions ran for at least 60 seconds, so this
is a bounded-resource timeout rather than a parse, binding, or vacuity failure.

The evidence is tied to the imported source SHA-256
`b5ffa63408944165b65f2b2a84e0f155ffd56e7dd321d5c5c24a1d90a0270add`
and configuration SHA-256
`69b318f12ff1406e18d9057870f1bee4046a7da05a2e4ab10dc5ad7d9acdb872`.
The result remains diagnostic: `semantic_pass: null` and
`official_pass: null`. It is not semantic gold and does not contribute to an
agent score.

The frozen evidence can be checked without rerunning TLC:

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-broad-twentysixth1-v1.json \
  --check
```
