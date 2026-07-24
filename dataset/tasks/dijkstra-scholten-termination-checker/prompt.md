# Natural-language formalization task

## Model

Model processes `Procs`, directed non-self links `Edges`, and a `Leader` with
no incoming edge. Initially only the leader is active.

## State

`active` records work. Per edge, `sentUnacked` counts expected acknowledgments,
`rcvdUnacked` counts acknowledgment debt, `msgs` counts work in transit, and
`acks` counts acknowledgments in transit. Non-leader `upEdge` is its overlay
parent or `NotAnEdge`. Initially all counters and parents are empty.

## Communication

Reliable natural counters abstract contents and order. Work follows an edge;
acknowledgments return in reverse.

## Transitions

`SendMsg(p)` adds work and expectation. `RcvMsg(p)` consumes work, adds debt,
activates its receiver, and chooses the arrival edge as parent if the receiver
was neutral. `SendAck(p)` may discharge non-parent debt immediately; final
parent debt only when doing so makes `p` neutral, which also clears its
parent. `RcvAck(p)` consumes an acknowledgment and expectation. `Idle(p)`
makes `p` inactive. `Next` selects one process action.

## Faults

No messages are lost, duplicated, or fabricated; processes do not crash.

## Fairness

Allow stuttering and require weak fairness of `Next`.

## Properties

`neutral(p)` means idle with no debt or expectation. `TypeOK` types maps and
parents. `CountersConsistent` balances edge accounting. `TreeWithRoot`
constrains the overlay. `DT1Inv` prevents false detection. `Terminated` means
all processes idle and no work in transit. `DT2` requires eventual leader
neutrality after termination.

## Observable Interface

Expose constants `Procs`, `Leader`, `Edges`; variables `active`,
`sentUnacked`, `rcvdUnacked`, `upEdge`, `msgs`, `acks`; and `InEdges(p)`,
`OutEdges(p)`, `NotAnEdge`, `TypeOK`, `neutral(p)`, `Init`, `SendMsg(p)`,
`RcvAck(p)`, `SendAck(p)`, `RcvMsg(p)`, `Idle(p)`, `Next`, `Spec`,
`CountersConsistent`, `TreeWithRoot`, `DT1Inv`, `Terminated`, `DT2`.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal.

## Source record
Grounded in the pinned [algorithm module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd687a/EWD687a.tla)
and [finite checker](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd687a/MCEWD687a.tla).
