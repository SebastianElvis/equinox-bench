# Spire single-value safety

## What this task is

This task asks an agent to reconstruct the bounded single-value Spire
consensus model from structured natural language. Proposers derive later
offers from quorum answers, consenters vote in increasing rounds, and primed
uniform quorum answers identify a chosen value.

## Why it was chosen

- It is a distributed consensus algorithm not already named in the candidate
  set's main Paxos and Raft families.
- The upstream artifact is old enough to have low frontier-model
  contamination risk and has a BSD-3-Clause license.
- The exact finite configuration checks agreement plus a strong inductive
  invariant and two structural safety properties, not only type correctness.
- The unchanged pinned configuration completes with a useful but manageable
  state space.
- The protocol requires several subtle distinctions: primed versus unprimed
  offers, same-round versus mixed-round quorum answers, bounded termination,
  and value propagation across rounds.

The task remains a candidate. It is not semantically calibrated and is not in
the scored slate.

## References

- [Pinned repository](https://github.com/obsidiandynamics/spire-tla/tree/bd241558169cb70f95bb97aed620c9160b932733)
- [Spire.tla](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/Spire.tla)
- [SpireSafe.tla](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/SpireSafe.tla)
- [SpireSafe.cfg](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/SpireSafe.cfg)
- [Upstream README](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/README.md)
- [Spire paper](https://www.techrxiv.org/articles/preprint/Spire_A_Cooperative_Phase-Symmetric_Solution_to_Distributed_Consensus/13531136)
- [BSD-3-Clause license](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/LICENSE)
