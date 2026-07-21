# CCF single-node transaction consistency

## What this task is

This task asks an agent to reconstruct Microsoft CCF's bounded model of the
externally visible behavior of a single-node service. It covers transaction
requests, execution in an append-only ledger, transaction responses, and
committed status responses.

## Why it was chosen

- It is an industrial transaction-history specification from a mature
  open-source system.
- Its main finite configuration checks 12 consistency, uniqueness,
  serializability, and observation invariants.
- A second unchanged upstream configuration reaches a committed transaction,
  which provides useful non-vacuity evidence.
- It is a different semantic surface from CCF's multi-node model, but both
  tasks remain in the same project lineage.

This package is source-ready. Hidden bidirectional semantic calibration is a
separate required step.

## Source diagnostic

The unchanged main configuration completed with 88,557 generated states,
63,449 distinct states, and depth 15. All four required actions were observed.
The unchanged commit-reachability configuration produced its intended
counterexample after 41 generated states, 34 distinct states, and depth 7.
That counterexample shows that a committed transaction is reachable. The
simple evaluator therefore records the combined multi-config diagnostic as a
failure, even though the primary correctness configuration passes.

## References

- [Pinned repository](https://github.com/microsoft/CCF/tree/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency)
- [Executable bounded root](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MCSingleNode.tla)
- [Single-node protocol](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/SingleNode.tla)
- [Main finite configuration](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MCSingleNode.cfg)
- [Commit-reachability configuration](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MCSingleNodeCommitReachability.cfg)
- [CCF Apache-2.0 license](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/LICENSE)
- [Pinned CommunityModules files](https://github.com/tlaplus/CommunityModules/tree/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/modules)
