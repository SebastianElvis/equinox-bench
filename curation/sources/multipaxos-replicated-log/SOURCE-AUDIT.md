# MultiPaxos replicated-log source and rights audit

## Primary sources

- [Pinned official TLA+ Examples index](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/MultiPaxos/README.md).
- [Pinned abstract `MultiPaxos.tla` artifact](https://github.com/nano-o/MultiPaxos/blob/308ddb36fb5374bd95a0b5bfbeb934926234564d/MultiPaxos.tla).
- [Pinned distributed artifact](https://github.com/nano-o/MultiPaxos/blob/308ddb36fb5374bd95a0b5bfbeb934926234564d/DistributedMultiPaxos.tla).
- [Pinned MIT license](https://github.com/nano-o/MultiPaxos/blob/308ddb36fb5374bd95a0b5bfbeb934926234564d/LICENSE.md).
- Robbert van Renesse and Deniz Altınbüken,
  [“Paxos Made Moderately Complex”](https://doi.org/10.1145/2673577),
  ACM Computing Surveys 47(3), 2015.
- Leslie Lamport,
  [“Generalized Consensus and Paxos”](https://www.microsoft.com/en-us/research/publication/generalized-consensus-and-paxos/),
  MSR-TR-2005-33.

## Relationship to the sources

The benchmark is a newly authored bounded abstraction. It preserves immutable
ballot ownership, persistent acceptor promises and votes, conservative
ballot-slot proposals, and independent highest-prior-vote recovery for every
slot. The source artifact omits explicit phase 2b, learners, and log
application; the benchmark adds their standard state-machine-replication
semantics and requires application to remain a contiguous learned prefix.

The model excludes reconfiguration, snapshots, client deduplication, state
transfer, Byzantine faults, real-time leases, and generalized commutative
commands.

## Why selected

MultiPaxos exposes errors absent from single-decree Paxos: cross-slot recovery,
phase-one reuse, immutable ballot leadership, same-ballot choice, out-of-order
learning, and in-order application. Short machine witnesses distinguish
models that borrow one slot's recovery result for another, learn from mixed
ballots, or apply across a log hole.

## Rights and disposition

The pinned artifact is MIT licensed. The prompt is new CC BY 4.0 benchmark
text; the oracle, PlusCal realization, traces, mutants, and evaluator evidence
are new Apache-2.0 material. The remediated semantics are frozen at task digest
`sha256:28b38689beb205b96a91e8ad28c8cb1660bfb3e86038defeb2e59ef2f2ac5216`,
pending independent Expert B review.
