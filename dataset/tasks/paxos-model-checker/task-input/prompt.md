# Natural-language formalization task

## Model

Model values `Value`, acceptors `Acceptor`, natural ballots, and intersecting
acceptor sets `Quorum`. Acceptors promise ballots and accept at most one value
per ballot.

## State

`V1[a]` is the greatest ballot promised by acceptor `a`; `V2[a]`
and `V3[a]` record its highest accepted ballot/value; `V4` is a set of
phase records. Initially promises and accepted ballots are -1, accepted
values are `None`, and no message exists.

## Communication

Messages are persistent set elements: phase-1 prepare, phase-1 promise with
prior accepted data, phase-2 proposal, and phase-2 acceptance.

## Transitions

`Phase1a(b)` broadcasts preparation for ballot `b`. `Phase1b(a)` responds to
a higher prepare, raises `V1[a]`, and reports the acceptor's prior vote.
`Phase2a(b,v)` requires phase-1 responses from a quorum at `b`; it must select
the value from the greatest reported accepted ballot, or any value if none
was reported. `Phase2b(a)` accepts a phase-2 proposal whose ballot is at
least the acceptor promise, updating promise and accepted state. `Next`
chooses any enabled phase action.

## Faults

Message delivery is asynchronous, but persistent message facts are not lost.
No Byzantine acceptor behavior occurs.

## Fairness

`Spec` has no fairness. `O11` combines protocol behavior with the source
voting abstraction; `O12` requires eventual nonempty chosen set under
its configured assumptions.

## Properties

`TypeOK` types acceptor state/messages. `Inv` combines typing and agreement.
The voting refinement exposes `votes`, `chosen`, `VotesSafe`, `OneVote`, and
`OneValuePerBallot`; checker invariants `O3` through `O6` and `O9`
validate the refinement.

## Observable Interface

Expose constants `Value`, `Acceptor`, `Quorum`; variables `V1`,
`V2`, `V3`, `V4`; and `Ballot`, `None`, `Message`, `TypeOK`,
`Init`, `Send(m)`, `Phase1a(b)`, `Phase1b(a)`, `Phase2a(b,v)`, `Phase2b(a)`,
`Next`, `Spec`, `votes`, `Inv`, plus checker operators `O11`,
`O12`, `O2`, `O1`, `O10`, `O3`, `O4`, `O5`, `O6`,
`O9`.

## Deliverables

Write executable `Solution.tla` in direct TLA+.
