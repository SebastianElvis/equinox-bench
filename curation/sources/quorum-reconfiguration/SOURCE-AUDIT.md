# quorum-reconfiguration source audit

## Classification

This task is an **expert-designed, paper-informed new oracle**. Its primary
reference is Lamport, Malkhi, and Zhou,
[“Vertical Paxos and Primary-Backup Replication”](https://lamport.azurewebsites.net/pubs/vertical-paxos.pdf),
PODC 2009,
[DOI 10.1145/1582716.1582783](https://doi.org/10.1145/1582716.1582783).
No author TLA+ module or executable artifact is claimed or used as the oracle.

## Source-to-task mapping

| Source idea | Benchmark realization |
|---|---|
| Configuration-indexed protocol rounds | Consecutive integer `epoch` and `pendingEpoch` |
| Recover information before activating a new configuration | `PrepareAck` old quorum followed by `InstallView` |
| Preserve earlier agreement across configuration change | Highest accepted epoch/value carried into `proposal` |
| Establish state in the new configuration | `WriteAck` strict majority of `pendingMembers` |
| Configuration activation boundary | Atomic `Commit` of epoch and membership |

## Newly authored semantics

The following are benchmark choices rather than claims of source equivalence:

- one decree and one active coordinator attempt;
- strict-majority quorums instead of general read/write quorum systems;
- no configuration master;
- explicit crash and recovery with durable accepted pairs;
- duplicate acknowledgements represented as idempotent set insertion;
- a finite consecutive epoch range;
- conditional liveness under an eventually stable quorum of the
  phase-relevant membership.

## Why selected

The task forces an NL-to-TLA+ agent to compose two membership domains and two
certificate phases while maintaining a value across epochs. Off-by-one
quorums, early membership installation, stale or same-epoch overwrite,
incorrect value recovery, volatile crash state, and weakened phase fairness
are independently observable. These mistakes are difficult to catch with
syntax, type checking, or a single agreement invariant.

## Rights and contamination

The scored prompt contains no paper pseudocode, TLA+ fragments, configuration
names, or master terminology. The prompt and finite oracle are newly authored
benchmark materials. The paper is referenced by direct author and DOI links;
no paper PDF is redistributed in the task package.

## Audit boundary

Pinned networkless-Docker evidence establishes direct-TLA+/PlusCal parity, 20
positive and 20 distinct negative traces, 12/12 retained-mutant
discrimination, and five fairness counterfactuals at frozen task digest
`sha256:d09eaf366fdb5765ad18695eac072b2a8af9540d1650f058c74a9efbe2b44455`.
See
[`MACHINE-AUDIT.md`](../../mutants/quorum-reconfiguration/MACHINE-AUDIT.md).
Independent finite-oracle review, blind reconstruction, lexical leakage
review, adjudication, and release signoff remain separate human curation
steps.
