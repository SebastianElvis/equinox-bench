# Natural-language formalization task

## Model

Model `N` nodes with asynchronous messages. A computation is terminated when
every node is inactive and every pending-message count is zero.

## State

`active` maps nodes to Booleans, `pending` maps nodes to natural counts, and
`terminationDetected` is Boolean. Initially activity is arbitrary, counts are
zero, and detection is false or already true exactly when terminated.

## Communication

An active node atomically increments any destination's pending count.
Receiving decrements one pending count and activates the receiver.

## Transitions

`Terminate(i)` deactivates active `i` and may detect newly reached
termination. `SendMsg(i,j)` adds pending work. `RcvMsg(i)` consumes work and
activates `i`. `DetectTermination` sets the flag only in a terminated state.
`Next` is their disjunction; `NextOrUnchanged` explicitly adds stuttering.

## Faults

There are no faults or message loss.

## Fairness

`Spec` requires weak fairness only of `DetectTermination`.

## Properties

Expose `TypeOK`, finite `StateConstraint`, safety `Safe`, `Quiescence`, `Live`,
inductive `IndInv`, action/trace quiescence invariants, and
`StableActionInvariant`.

## Observable Interface

Expose constant `N`; variables `active`, `pending`, `terminationDetected`;
and `Node`, `terminated`, `Init`, `Terminate(i)`, `SendMsg(i,j)`,
`RcvMsg(i)`, `DetectTermination`, `Next`, `NextOrUnchanged`, `Spec`, and
every Properties operator.

## Deliverables

Write executable `Solution.tla`.

## Source record
Grounded in the pinned [asynchronous termination abstraction](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd998/AsyncTerminationDetection.tla).
