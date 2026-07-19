# Fast Paxos

## Summary

This public development task asks an agent to formalize Fast Paxos: acceptors
can vote directly in fast ballots, while a coordinator uses a later classic
ballot to resolve collisions. The central difficulty is deciding which value,
if any, might already have been chosen before recovery.

## Why selected

Fast Paxos is a compact but unusually discriminating NL-to-TLA+ problem.
Models that look like ordinary Paxos often use the wrong quorum for a fast
decision, collapse fast and classic ballots, select the simple majority of
phase-one replies, or let recovery overwrite a value that could have been
chosen outside the reporting quorum. It therefore tests relational quorum
reasoning rather than TLA+ syntax alone.

## Key semantic discriminators

The task retains:

- distinct fast and classic ballots and quorum families;
- direct, potentially conflicting fast votes;
- the paper's potentially-chosen predicate over the intersection of a
  reporting classic quorum and a possible fast quorum;
- collision cases where recovery is forced and cases where it is free;
- one conservative coordinator request in each classic ballot;
- ballot fencing and persisted prior-vote reports; and
- safety under stopping/loss, with progress only on the stated weakly fair
  path.

It deliberately excludes multi-decree logging, reconfiguration, Byzantine
faults, and the paper's optional uncoordinated recovery.

## Provenance

The task is derived from the pinned official TLA+ Examples artifact and
audited against Lamport's primary paper. The oracle is newly written and does
not copy artifact code.

## References

- Leslie Lamport, [*Fast Paxos*](https://doi.org/10.1007/s00446-006-0005-x),
  *Distributed Computing* 19(2), 79–103 (2006).
- [Microsoft Research publication page and author-hosted report](https://www.microsoft.com/en-us/research/publication/fast-paxos/).
- [Pinned official TLA+ Examples `SimplifiedFastPaxos` artifact](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SimplifiedFastPaxos).
- [Pinned simplified `FastPaxos.tla`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SimplifiedFastPaxos/FastPaxos.tla).
- [Pinned Examples MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md).

Archived sources:

- `docs/related-work/2006-lamport-fast-paxos-distributed-computing.pdf`;
- `docs/related-work/2006-lamport-fast-paxos-distributed-computing.RIGHTS.md`;
- `docs/related-work/2024-lim-gandhi-simplified-fast-paxos-artifact.pdf`;
- `docs/related-work/2024-lim-gandhi-simplified-fast-paxos-artifact.tla`; and
- `docs/related-work/2024-lim-gandhi-simplified-fast-paxos-artifact.MIT.LICENSE.md`.

## Review status

Machine audit is complete. Independent source-to-oracle expert review, blind
reconstruction, and release signoff remain pending.
