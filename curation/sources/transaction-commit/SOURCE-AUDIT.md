# Transaction Commit source and rights audit

## Identified sources

The primary publication is Jim Gray and Leslie Lamport, “Consensus on
Transaction Commit,” ACM TODS 31(1), 2006, DOI
[`10.1145/1132863.1132867`](https://doi.org/10.1145/1132863.1132867).
The archived local PDF is the public arXiv version
[`cs/0408036`](https://arxiv.org/abs/cs/0408036), SHA-256
`2dd4e58a8b317678ebcc35c7b423b5f15f6a69195d0b07c3bddab38096204251`.

The executable source is the official
[`tlaplus/Examples`](https://github.com/tlaplus/Examples) repository at
revision `47b0e2cc0268836b89f5ce451f38e5df5f1cf773`. The selected files are
`TCommit.tla` (abstract contract) and `TwoPhase.tla` (operational protocol).

## Semantic audit

The paper's Section 2 defines abstract transaction commit and Section 3
defines 2PC. Appendix A states the safety specifications. The operational
artifact says explicitly that it:

- models sent messages as a monotone set and does not separately model
  receipt;
- omits Prepare requests from the manager;
- omits RM-to-manager Abort notifications;
- permits spontaneous manager abort while undecided;
- specifies safety, not liveness.

The benchmark oracle has the same 12, 56, and 288 projected reachable states
as the pinned `TwoPhase.tla` for one, two, and three RMs, respectively.
Direct TLA+ and the generated PlusCal implementation have identical projected
counts in every scope.

This is not a crash/recovery model. The paper discusses 2PC blocking and
Paxos Commit, but those facts do not add failure transitions or progress
properties to the selected artifact.

## Rights

The TLA+ Examples repository declares all examples MIT licensed. The pinned
files are redistributed with the repository license notice. The paper PDF is
retained as an unmodified research copy obtained from arXiv; its metadata and
source URL are recorded, and no broader redistribution license is inferred.
New benchmark prose is CC BY 4.0 and new code is Apache-2.0 under the
repository policy.
