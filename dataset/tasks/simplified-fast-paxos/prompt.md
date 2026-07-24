# Natural-language formalization task

## Model

Model simplified Fast Paxos with a unique coordinator. Replicas communicate
directly and stable acceptor state survives failure, so failures are
indistinguishable from pauses. Constants define replicas, proposal values,
ballots, classic quorums, fast ballots, and fast quorums. Classic quorums
intersect; fast quorums meet the documented three-quarters size rule; every
classic quorum intersects every pair of fast quorums.

## State

Record the append-only message set, the learned decision or distinguished
`none`, each acceptor's highest promised ballot, accepted ballot, and accepted
value, and the coordinator's collision-resolution value. Initially the
message set is empty, no decision or coordinator value exists, and every
acceptor's ballot records are zero with accepted value `none`.

## Communication

Use phase-1 request/response and phase-2 request/response records from classic
Paxos. A special phase-2 value `any`, distinct from proposal values and
`none`, opens a fast ballot. Sending adds a record to the message set;
delivery and recipients are implicit in action guards.

## Transitions

- The coordinator may start a fast ballot by adding a phase-2 request carrying
  `any`.
- An acceptor processing such a request chooses a proposal value consistent
  with any value it already accepted, advances its ballot records, and emits
  at most one phase-2 response for that ballot.
- A value may be learned in a fast ballot after every member of some fast
  quorum has responded in that ballot and all responses contain one value.
- To resolve a fast-ballot collision, the coordinator chooses a later classic
  ballot and a complete fast quorum of responses containing multiple values.
  If one value has a strict majority within those responses it must be
  selected; otherwise any represented value may be selected. At most one
  phase-2 request is added for the classic ballot.
- Classic acceptor processing follows ordinary Paxos phase 2: an acceptor
  accepts a request at least as high as its promise, updates stable ballot and
  value state, and emits a response.
- A classic value is learned after a complete classic quorum responds for one
  classic ballot.

`FastNext` contains only these fast and classic phase-2 actions; phase 1 is
omitted because the coordinator is unique.

## Faults

No explicit fault transition is modeled. Stable storage makes stop/restart
equivalent to a process pause.

## Fairness

Require strong fairness separately for fast decision and classic decision
actions.

## Properties

`FastTypeOK` gives all inherited Paxos and coordinator-value state domains.
`FastNontriviality` requires a learned fast value to have appeared in a
fast-ballot phase-2 response. `PaxosConsistency` requires at most one learned
value across the behavior.

## Observable Interface

Expose the following names exactly:

- Constants: `any`, `none`, `Replicas`, `Values`, `Ballots`, `Quorums`,
  `FastQuorums`, `FastBallots`
- Variables: `messages`, `decision`, `maxBallot`, `maxVBallot`, `maxValue`,
  `cValue`
- Required operators: `FastInit`, `FastNext`, `FastSpec`, `FastTypeOK`,
  `FastNontriviality`, `PaxosConsistency`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. It may
introduce helpers and auxiliary state, but the required observable state and
operators must retain the behavior above.

## Source record
This prompt paraphrases the assumptions and action commentary in the pinned
[Fast Paxos module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SimplifiedFastPaxos/FastPaxos.tla)
and its inherited
[Paxos module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SimplifiedFastPaxos/Paxos.tla).
