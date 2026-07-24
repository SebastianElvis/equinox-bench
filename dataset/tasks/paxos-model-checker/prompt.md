# Natural-language formalization task

## Model

Model values `Value`, acceptors `Acceptor`, natural ballots, and intersecting
acceptor sets `Quorum`. Acceptors promise ballots and accept at most one value
per ballot.

## State

`maxBal[a]` is the greatest ballot promised by acceptor `a`; `maxVBal[a]`
and `maxVal[a]` record its highest accepted ballot/value; `msgs` is a set of
phase records. Initially promises and accepted ballots are -1, accepted
values are `None`, and no message exists.

## Communication

Messages are persistent set elements: phase-1 prepare, phase-1 promise with
prior accepted data, phase-2 proposal, and phase-2 acceptance.

## Transitions

`Phase1a(b)` broadcasts preparation for ballot `b`. `Phase1b(a)` responds to
a higher prepare, raises `maxBal[a]`, and reports the acceptor's prior vote.
`Phase2a(b,v)` requires phase-1 responses from a quorum at `b`; it must select
the value from the greatest reported accepted ballot, or any value if none
was reported. `Phase2b(a)` accepts a phase-2 proposal whose ballot is at
least the acceptor promise, updating promise and accepted state. `Next`
chooses any enabled phase action.

## Faults

Message delivery is asynchronous, but persistent message facts are not lost.
No Byzantine acceptor behavior occurs.

## Fairness

`Spec` has no fairness. `MCLSpec` combines protocol behavior with the source
voting abstraction; `MCLiveness` requires eventual nonempty chosen set under
its configured assumptions.

## Properties

`TypeOK` types acceptor state/messages. `Inv` combines typing and agreement.
The voting refinement exposes `votes`, `chosen`, `VotesSafe`, `OneVote`, and
`OneValuePerBallot`; checker invariants `Inv1` through `Inv4` and `MCIProp`
validate the refinement.

## Observable Interface

Expose constants `Value`, `Acceptor`, `Quorum`; variables `maxBal`,
`maxVBal`, `maxVal`, `msgs`; and `Ballot`, `None`, `Message`, `TypeOK`,
`Init`, `Send(m)`, `Phase1a(b)`, `Phase1b(a)`, `Phase2a(b,v)`, `Phase2b(a)`,
`Next`, `Spec`, `votes`, `Inv`, plus checker operators `MCLSpec`,
`MCLiveness`, `ITypeOK`, `IInv`, `MCISpec`, `Inv1`, `Inv2`, `Inv3`, `Inv4`,
`MCIProp`.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal.

## Source record
Grounded in the pinned [Paxos module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Paxos/Paxos.tla)
and [model-checking wrapper](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Paxos/MCPaxos.tla).
