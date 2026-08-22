# Natural-language formalization task

## Model

Model an abstract lock repeatedly used by exactly processes 1 and 2.

## State

`V1` is 1 when available and 0 when held. `V2` maps each process to
noncritical `"l0"`, acquiring `"l1"`, critical `"cs"`, or unlocking `"l2"`.
Initially the lock is available and both processes are noncritical.

## Shared-memory interaction

Lock acquisition atomically waits for availability and changes the lock to
held. Unlock atomically restores availability.

## Transitions

`A2(self)` advances from noncritical work to acquisition without changing the
lock. `A3(self)` requires lock 1, changes it to 0, and enters the critical
control. `A1(self)` performs a critical step and advances to unlock.
`A4(self)` restores lock 1 and returns noncritical. `A5(self)` combines those
four actions and `Next` chooses one process. `Spec` permits stuttering.

## Faults

There are no crashes, cancellation, reentrancy, weak-memory effects, or
dynamic processes.

## Fairness

No fairness condition is imposed.

## Properties

`O3` checks lock and control domains. `O4(i)` includes the critical and
unlock controls. `O1` prohibits two distinct processes in those controls
and requires the lock to be held whenever one exists.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: none
- Variables: `V1`, `V2`
- Actions: `A1(self)`, `A2(self)`, `A3(self)`, `A4(self)`, `A5(self)`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4(i)`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
