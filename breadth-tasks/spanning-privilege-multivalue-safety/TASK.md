# Spanning Privilege multi-value safety

## What this task is

This task asks an agent to reconstruct the Spanning Privilege composition of
single-value consensus slots. A proposer can acquire a bounded span of
privileged slots, exercise that privilege, learn chosen markers, and lose its
transient privilege state across reset and recovery.

## Why it was chosen

- It adds a topology of interacting consensus slots and privilege epochs that
  is different from a standard Paxos or Raft log.
- The upstream artifact has a BSD-3-Clause license and predates current
  frontier coding agents.
- The exact finite configuration completes quickly and checks four meaningful
  safety invariants beyond type correctness.
- The task combines partial maps, abstract nondeterministic consensus,
  multi-slot spacing rules, crash/recovery epochs, neutral versus marked
  values, and learned versus merely proposed privilege.

This surface and the single-value Spire surface are related and should count
as one lineage family in benchmark statistics. The task remains a candidate;
it is not semantically calibrated and is not in the scored slate.

## References

- [Pinned repository](https://github.com/obsidiandynamics/spire-tla/tree/bd241558169cb70f95bb97aed620c9160b932733)
- [SP.tla](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/SP.tla)
- [SPSafe.tla](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/SPSafe.tla)
- [SPSafe.cfg](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/SPSafe.cfg)
- [Upstream README](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/README.md)
- [Spire and Spanning Privilege paper](https://www.techrxiv.org/articles/preprint/Spire_A_Cooperative_Phase-Symmetric_Solution_to_Distributed_Consensus/13531136)
- [BSD-3-Clause license](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/LICENSE)
