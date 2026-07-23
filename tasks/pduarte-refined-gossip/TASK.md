# Pduarte refined fair gossip

## What this task is

This task models growing knowledge sets sent through explicit directed
single-message channels. Per-channel weak fairness drives eventual convergence.

## Why it was chosen

- It makes communication topology and parameterized fairness operational.
- The exact MIT-licensed source includes both safety and liveness checks.
- Its upstream documentation contrasts this model with a global message-pool
  model where the same convergence argument fails.
- It is small enough to support frequent diagnostics.

This task is source-ready but not semantically calibrated.

## Lineage

Its independent lineage is `fair-pair-channel-gossip`.

## References

- [Pinned repository](https://github.com/pduarte21/tla-plus-by-example/tree/e95ed0ca7925fd307a3b7dc3475519e5190d0ec6)
- [RefinedGossip.tla](https://github.com/pduarte21/tla-plus-by-example/blob/e95ed0ca7925fd307a3b7dc3475519e5190d0ec6/models/03-distributed-systems/gossip-protocol/model-2-refined-gossip/RefinedGossip.tla)
- [RefinedGossip.cfg](https://github.com/pduarte21/tla-plus-by-example/blob/e95ed0ca7925fd307a3b7dc3475519e5190d0ec6/models/03-distributed-systems/gossip-protocol/model-2-refined-gossip/RefinedGossip.cfg)
- [Gossip documentation](https://github.com/pduarte21/tla-plus-by-example/blob/e95ed0ca7925fd307a3b7dc3475519e5190d0ec6/models/03-distributed-systems/gossip-protocol/README.md)
- [MIT license](https://github.com/pduarte21/tla-plus-by-example/blob/e95ed0ca7925fd307a3b7dc3475519e5190d0ec6/LICENSE)
