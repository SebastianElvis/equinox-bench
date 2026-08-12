# Natural-language formalization task

## Model

Model `N` nodes with asynchronous messages. A computation is terminated when
every node is inactive and every pending-message count is zero.

## State

`V1` maps nodes to Booleans, `V2` maps nodes to natural counts, and
`V3` is Boolean. Initially activity is arbitrary, counts are
zero, and detection is false or already true exactly when terminated.

## Communication

An active node atomically increments any destination's pending count.
Receiving decrements one pending count and activates the receiver.

## Transitions

`A4(i)` deactivates active `i` and may detect newly reached
termination. `A3(i,j)` adds pending work. `A2(i)` consumes work and
activates `i`. `A1` sets the flag only in a terminated state.
`Next` is their disjunction; `O3` explicitly adds stuttering.

## Faults

There are no faults or message loss.

## Fairness

`Spec` requires weak fairness only of `A1`.

## Properties

Expose `O11`, finite `O10`, safety `O8`, `O5`, `O2`,
inductive `O1`, action/trace quiescence invariants, and
`O9`.

## Observable Interface

Expose constant `N`; variables `V1`, `V2`, `V3`;
and `O4`, `O12`, `Init`, `A4(i)`, `A3(i,j)`,
`A2(i)`, `A1`, `Next`, `O3`, `Spec`, and
every Properties operator.

## Deliverables

Write executable `Solution.tla`.
