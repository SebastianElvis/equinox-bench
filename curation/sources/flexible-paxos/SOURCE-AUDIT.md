# Flexible Paxos source and rights audit

## Primary sources

- Heidi Howard, Dahlia Malkhi, and Alexander Spiegelman,
  [“Flexible Paxos: Quorum Intersection Revisited”](https://doi.org/10.4230/LIPIcs.OPODIS.2016.25),
  OPODIS 2016.
- [Pinned `fpaxos-tlaplus` artifact at revision
  `89cab546f62172c8f346673983b09f7315561024`](https://github.com/fpaxos/fpaxos-tlaplus/tree/89cab546f62172c8f346673983b09f7315561024).
- [Pinned official TLA+ Examples index
  entry](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/fpaxos/README.md).

The paper is CC BY 3.0 and the artifact is MIT licensed. The archived paper,
rights statement, artifact specification, and artifact license are recorded
under `docs/related-work/`.

## Relationship to the source

The benchmark is a newly authored, bounded one-decree abstraction. It
preserves the source's defining semantic distinction: every phase-one quorum
must intersect every phase-two quorum, while quorums within either family need
not intersect one another. It models persistent prepare requests, promise
reports, accept requests, votes, and learned values. A later ballot must select
the value from the highest reported prior ballot when such a vote exists.

The abstraction deliberately excludes multi-decree logs, reconfiguration,
leases, Byzantine faults, and dynamic quorum selection. These exclusions keep
the finite model exhaustive without removing the cross-family intersection
and recovery obligations that make Flexible Paxos distinctive.

## Why selected

This task distinguishes agents that merely reproduce majority Paxos from
agents that understand the actual Flexible Paxos safety condition. The legal
scopes include internally disjoint phase-one and phase-two families. The
negative witnesses and mutants cover mixed phase-one reports, partial
quorums, incorrect prior-vote selection, non-ballot-local learning, stale
ballots, and missing fairness.

## Rights and disposition

The structured prompt is new CC BY 4.0 benchmark text. The oracle, PlusCal
realization, traces, mutants, and evaluator evidence are new Apache-2.0
material. The task is selected for the public development split pending
independent Expert B source-to-oracle review and release signoff.

The remediated source-derived semantics are frozen at task digest
`sha256:e92f613e43ba7003460a23373d424851458dee529f62f7dd0075e49e0ea46f66`.
Direct TLA+ and genuine PlusCal both pass the pinned networkless evaluator;
independent Expert B review remains pending.
