# Natural-language formalization task

## Model

Model an abstract reusable barrier for `N` positive-numbered processes. Each
process alternates between being outside the barrier and waiting inside it.
The barrier releases the group only when every process is waiting.

## State

`pc` maps every process in `ProcSet` to outside control `"b0"` or waiting
control `"b1"`. Initially every process is outside.

## Shared-memory interaction

Entering the barrier changes one process from outside to waiting. Release is
one atomic group transition that changes every process from waiting back to
outside, enabling repeated barrier rounds.

## Transitions

`b0(self)` moves the named outside process to the waiting control.
`b1` is enabled only when every process is waiting and atomically returns
every process to the outside control. `Next` chooses one entry transition or
the group release, and `Spec` permits stuttering.

## Faults

There are no crashes, timeouts, cancellation, dynamic processes, partial
release, or weak-memory effects.

## Fairness

No fairness condition is imposed.

## Properties

`TypeOK` checks the program-counter domain. `BarrierProperty` is a temporal
property requiring that a waiting process cannot leave in a step while any
other process is outside.

## Observable Interface

Expose exactly:

- Constant: `N`
- Variable: `pc`
- Actions: `b0(self)`, `b1`
- Operators: `ProcSet`, `Init`, `Next`, `Spec`, `TypeOK`,
  `BarrierProperty`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[abstract reusable barrier](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/barriers/Barrier.tla)
and [barrier artifact documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/barriers/README.md).
