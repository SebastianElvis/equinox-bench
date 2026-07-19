# Paxos (single decree)

## Summary

This public development task asks an agent to reconstruct Lamport's
single-decree Paxos protocol: prepare requests, persistent promises, safe
proposal selection, accept requests, accepted votes, and learning.

## Why selected

Paxos is a recognizable anchor with a compact state machine but a demanding
semantic core. Models that parse and reach decisions often fail agreement by
using an arbitrary value after phase one, selecting the wrong prior vote, or
allowing an acceptor to accept below a later promise. The task is useful for
stabilizing trace projection, record-valued observables, quorum mutations,
fairness checks, and direct-TLA+/PlusCal equivalence before harder private
protocols are scored.

## Key semantic discriminators

- promises are strictly monotone;
- promise replies snapshot the acceptor's prior accepted ballot and value;
- phase two needs a complete quorum of promises for the same ballot;
- the proposal carries the value from the highest prior accepted ballot;
- only one proposal is sent per ballot;
- acceptors reject proposals below their highest promise;
- learning requires matching phase-two votes from one quorum; and
- pairwise quorum intersection is an explicit model assumption.

This task deliberately excludes MultiPaxos, replicated logs, distinguished
leaders, leases, reconfiguration, and EPaxos dependencies.

## Provenance

The executable oracle is a bounded adaptation of the official MIT-licensed
TLA+ Examples `Paxos.tla` module. Variable names are made explicit for the
benchmark interface, and a learner action and bounded ballot domain are added.
The safety rule and message-set abstraction remain source-faithful. The
natural-language explanation is checked against *Paxos Made Simple*.

## References

- [Official pinned Paxos artifact](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Paxos)
- [Pinned artifact MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md)
- Leslie Lamport, [“Paxos Made Simple”](https://lamport.azurewebsites.net/pubs/paxos-simple.pdf), 2001.
- Archived paper: `docs/related-work/2001-lamport-paxos-made-simple.pdf`
- Archived artifact license:
  `docs/related-work/tlaplus-examples-47b0e2c.LICENSE`

## Review status

The oracle, tests, trace corpus, and mutants are public development material.
Independent source review and blind reconstruction remain desirable before a
versioned benchmark release.
