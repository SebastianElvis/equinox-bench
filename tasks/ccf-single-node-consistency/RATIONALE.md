# Selection rationale: CCF single-node consistency

## What it is

This is Microsoft CCF's bounded single-node model for externally visible
read-write transaction history and an append-only ledger. The upstream model
has no view changes, rollback, or invalid transaction status.

## Why it is chosen

The model gives the benchmark a production-derived transaction task with
multiple phases: request, execution, response, and commit notification. The
main exact configuration checks 12 non-type invariants. The second exact
configuration checks that a committed transaction is reachable. Both finish
quickly enough for repeated diagnostics. We treat it as a different semantic
surface in the existing CCF lineage, not as a new independent lineage.

## Immutable sources and licenses

- [Bounded model-checking root](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MCSingleNode.tla)
- [Single-node behavior](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/SingleNode.tla)
- [External history model](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/ExternalHistory.tla)
- [History invariants](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/ExternalHistoryInvars.tla)
- [Main finite configuration](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MCSingleNode.cfg)
- [Commit-reachability configuration](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MCSingleNodeCommitReachability.cfg)
- [CCF Apache-2.0 license](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/LICENSE)
- [CommunityModules MIT license](https://github.com/tlaplus/CommunityModules/blob/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/LICENSE)

Every imported file is byte-identical to the file at its recorded commit.
Hidden semantic calibration remains required before official scoring.
