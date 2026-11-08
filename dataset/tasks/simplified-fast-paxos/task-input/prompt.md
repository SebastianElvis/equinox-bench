# Natural-language formalization task

## Model

Model a simplified fast-round consensus protocol with a unique coordinator. Replicas communicate
directly and stable acceptor state survives failure, so failures are
indistinguishable from pauses. Constants define replicas, proposal values,
ballots, classic quorums, fast ballots, and fast quorums. Classic quorums
intersect; fast quorums meet the documented three-quarters size rule; every
classic quorum intersects every pair of fast quorums.

## State

`V6` is the append-only message set. `V2` is the learned decision or `none`.
`V3`, `V4`, and `V5` map each acceptor to its highest promised ballot,
accepted ballot, and accepted value. `V1` is the coordinator's
collision-resolution value. Initially the message set is empty, no decision or
coordinator value exists, and every acceptor's ballot records are zero with
accepted value `none`.

## Communication

Use phase-1 request/response and phase-2 request/response records of a classic
ballot-based consensus protocol. A special phase-2 value `any`, distinct from proposal values and
`none`, opens a fast ballot. Only phase-2 records are sent. Each message in
`V6` is a record, and its `"type"` field holds the message kind:

- A phase-2 request has fields `"type"` (equal to `"P2a"`), `"ballot"` (the
  ballot), and `"value"` (a proposal value or `any`).
- A phase-2 response has fields `"type"` (equal to `"P2b"`), `"ballot"` (the
  ballot), `"acceptor"` (the responding acceptor), and `"value"` (the
  accepted proposal value). Sending adds a record to the message set;
delivery and recipients are implicit in action guards.

## Transitions

- `O5` lets the coordinator start a fast ballot by adding a phase-2 request
  carrying `any`.
- In `O11`, an acceptor processing such a request chooses a value consistent
  with any value it already accepted, advances its ballot records, and emits
  at most one phase-2 response for that ballot.
- In `O7`, a value may be learned in a fast ballot after every member of a fast
  quorum has responded in that ballot and all responses contain one value.
- In `O1`, the coordinator resolves a fast-ballot collision. It chooses a later classic
  ballot and a complete fast quorum of responses containing multiple values.
  If one value has a strict majority within those responses it must be
  selected; otherwise any represented value may be selected. At most one
  phase-2 request is added for the classic ballot.
- `O2` is classic acceptor processing. An acceptor
  accepts a request at least as high as its promise, updates stable ballot and
  value state, and emits a response.
- In `O4`, a classic value is learned after a complete classic quorum responds for one
  classic ballot.

`O3` is the set of ballots outside `FastBallots`. `O14(M, v)` tests whether
messages with value `v` form a strict majority of `M`. `O6` states the fast
quorum assumptions. `O8` is the initial predicate. `O9` contains only these
fast and classic phase-2 actions. Phase 1 is omitted because the coordinator
is unique. `O12` starts in `O8`, permits `O9` and stuttering, and applies the
two strong-fairness conditions.

## Faults

No explicit fault transition is modeled. Stable storage makes stop/restart
equivalent to a process pause.

## Fairness

Require strong fairness separately for fast decision and classic decision
actions.

## Properties

`O13` gives all inherited consensus and coordinator-value state domains.
`O10` requires a learned fast value to have appeared in a
fast-ballot phase-2 response. The consistency property requires at most one
learned value across the behavior.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Ballots`, `FastBallots`, `FastQuorums`, `Quorums`, `Replicas`, `Values`, `any`, `none`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14(M, v)`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
