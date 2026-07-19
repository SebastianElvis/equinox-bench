# MultiPaxos replicated log

## Summary

This public development task asks an agent to reconstruct MultiPaxos as a
bounded replicated log: a leader establishes one ballot with phase one,
recovers each slot independently, drives many phase-two instances, learns
chosen slots, and applies only a contiguous prefix.

## Why selected

MultiPaxos exposes errors hidden by single-decree Paxos. A plausible model can
preserve agreement in each isolated slot yet fail when a new leader recovers
partially accepted commands, reuse one slot's recovery result for another,
change leader within a ballot, learn from mixed ballots, or apply across a
hole. These distinctions make it an appropriate harder public task following
the single-decree anchor.

## Key semantic discriminators

- every ballot has a unique leader and one phase one covers all slots;
- a promise atomically reports the acceptor's highest prior vote per slot;
- safe-value recovery takes the highest reported ballot independently in
  every slot;
- an active leader may issue phase two for several slots without repeating
  phase one;
- each `(ballot, slot)` is conservative;
- choice needs a same-ballot, same-command quorum;
- learning may be out of order, while application cannot cross a gap; and
- safety tolerates stopping and message loss, whereas progress assumes the
  weakly fair nonfaulty path stated in the prompt.

This is materially different from `paxos-single-decree`: it includes ballot
leadership, cross-slot phase-one reuse, per-slot recovery, a replicated log,
and ordered application.

## Provenance

The pinned official TLA+ Examples entry links Giuliano Losa's MIT-licensed
MultiPaxos artifact. Its abstract module supplies the persistent per-acceptor
ballot/vote history, conservative-ballot condition, and highest-prior-vote
rule; its distributed module supplies phase 1a/1b and 2a message semantics.
The artifact deliberately omits learners and 2b messages. This benchmark adds
those and the contiguous application layer using the state-machine
replication presentation in the cited papers.

## References

- [Pinned official TLA+ Examples index](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/MultiPaxos/README.md)
- [Pinned external `MultiPaxos.tla` artifact](https://github.com/nano-o/MultiPaxos/blob/308ddb36fb5374bd95a0b5bfbeb934926234564d/MultiPaxos.tla)
- [Pinned external distributed artifact](https://github.com/nano-o/MultiPaxos/blob/308ddb36fb5374bd95a0b5bfbeb934926234564d/DistributedMultiPaxos.tla)
- [Pinned artifact MIT license](https://github.com/nano-o/MultiPaxos/blob/308ddb36fb5374bd95a0b5bfbeb934926234564d/LICENSE.md)
- Leslie Lamport, [*Generalized Consensus and Paxos*](https://www.microsoft.com/en-us/research/publication/generalized-consensus-and-paxos/), MSR-TR-2005-33 (the report has no DOI).
- Robbert van Renesse and Deniz Altınbüken,
  [*Paxos Made Moderately Complex*](https://doi.org/10.1145/2673577),
  ACM Computing Surveys 47(3), 2015.
- Archived papers:
  `docs/related-work/2005-lamport-generalized-consensus-paxos-msr-tr.pdf`
  and
  `docs/related-work/2015-van-renesse-altinbuken-paxos-moderately-complex.pdf`.
- Archived artifact license:
  `docs/related-work/2023-losa-multipaxos-artifact-MIT.LICENSE.txt`.

## Review status

Machine audit is complete. Independent artifact-to-oracle review, blind
reconstruction, and release signoff remain pending.
