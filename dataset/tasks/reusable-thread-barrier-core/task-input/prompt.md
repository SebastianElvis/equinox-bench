# Natural-language formalization task

## Model

Model an abstract reusable barrier for `N` positive-numbered processes. Each
process alternates between being outside the barrier and waiting inside it.
The barrier releases the group only when every process is waiting.

## State

`V1` maps every process in `O2` to outside control `"b0"` or waiting
control `"b1"`. Initially every process is outside.

## Shared-memory interaction

Entering the barrier changes one process from outside to waiting. Release is
one atomic group transition that changes every process from waiting back to
outside, enabling repeated barrier rounds.

## Transitions

`A1(self)` moves the named outside process to the waiting control.
`A2` is enabled only when every process is waiting and atomically returns
every process to the outside control. `Next` chooses one entry transition or
the group release, and `Spec` permits stuttering.

## Faults

There are no crashes, timeouts, cancellation, dynamic processes, partial
release, or weak-memory effects.

## Fairness

No fairness condition is imposed.

## Properties

`O3` checks the program-counter domain. `O1` is a temporal
property requiring that a waiting process cannot leave in a step while any
other process is outside.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `N`
- Variables: `V1`
- Actions: `A1(self)`, `A2`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
