# Flexible Paxos

## Summary

This public development task asks an agent to formalize one-decree Flexible
Paxos with separate phase-one and phase-two quorum families. Only
cross-phase intersection is required. Legal supplied scopes contain
internally disjoint phase-one or phase-two quorums.

## Why selected

Flexible Paxos isolates a subtle but foundational consensus fact that ordinary
Paxos descriptions obscure: safety needs intersection between phases, not
within each phase. It discriminates models that reflexively impose a single
majority family, accidentally reject legal disjoint quorums, mix promises from
different phase-one quorums, fail to carry the highest prior vote, or combine
phase-two votes across ballots. It is compact enough for exhaustive TLC while
requiring genuine protocol reasoning.

## Key semantic discriminators

The oracle retains:

- distinct phase-one and phase-two quorum families;
- cross-family intersection with no within-family intersection axiom;
- complete phase-one reports from one quorum;
- highest-prior-ballot recovery;
- strict promise fencing and non-strict same-ballot acceptance;
- one request and one vote per acceptor/ballot;
- ballot-local learning through a phase-two quorum; and
- safety under loss/stopping, with progress only on an explicitly weakly fair
  path.

The task deliberately excludes multi-decree logs, leases, reconfiguration,
Byzantine behavior, and dynamic quorum selection.

## Provenance

The task is derived from the primary OPODIS paper, its pinned MIT-licensed
TLA+ artifact, and the pinned official TLA+ Examples index. The oracle is
newly written and does not copy artifact expressions.

## References

- Heidi Howard, Dahlia Malkhi, and Alexander Spiegelman,
  [*Flexible Paxos: Quorum Intersection Revisited*](https://doi.org/10.4230/LIPIcs.OPODIS.2016.25),
  OPODIS 2016.
- [Dagstuhl publication page and CC BY metadata](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.OPODIS.2016.25).
- [Pinned `fpaxos-tlaplus` artifact](https://github.com/fpaxos/fpaxos-tlaplus/tree/89cab546f62172c8f346673983b09f7315561024).
- [Pinned artifact specification](https://github.com/fpaxos/fpaxos-tlaplus/blob/89cab546f62172c8f346673983b09f7315561024/FPaxos.tla).
- [Pinned artifact MIT license](https://github.com/fpaxos/fpaxos-tlaplus/blob/89cab546f62172c8f346673983b09f7315561024/LICENSE.md).
- [Pinned official TLA+ Examples index entry](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/fpaxos/README.md).

Archived sources:

- `docs/related-work/2016-howard-malkhi-spiegelman-flexible-paxos-opodis.pdf`;
- `docs/related-work/2016-howard-malkhi-spiegelman-flexible-paxos-opodis.RIGHTS.md`;
- `docs/related-work/2016-howard-flexible-paxos-artifact.tla`;
- `docs/related-work/2016-howard-flexible-paxos-artifact.MIT.LICENSE.md`; and
- `docs/related-work/2026-tlaplus-examples-fpaxos-index.md`.

## Review status

The task remains pending independent source-to-oracle expert review, blind
reconstruction, and release signoff.
