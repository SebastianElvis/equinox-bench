# Natural-language formalization task

## Model

Model an abstract lock repeatedly used by exactly processes 1 and 2.

## State

`lock` is 1 when available and 0 when held. `pc` maps each process to
noncritical `"l0"`, acquiring `"l1"`, critical `"cs"`, or unlocking `"l2"`.
Initially the lock is available and both processes are noncritical.

## Shared-memory interaction

Lock acquisition atomically waits for availability and changes the lock to
held. Unlock atomically restores availability.

## Transitions

`l0(self)` advances from noncritical work to acquisition without changing the
lock. `l1(self)` requires lock 1, changes it to 0, and enters the critical
control. `cs(self)` performs a critical step and advances to unlock.
`l2(self)` restores lock 1 and returns noncritical. `proc(self)` combines those
four actions and `Next` chooses one process. `Spec` permits stuttering.

## Faults

There are no crashes, cancellation, reentrancy, weak-memory effects, or
dynamic processes.

## Fairness

No fairness condition is imposed.

## Properties

`TypeOK` checks lock and control domains. `lockcs(i)` includes the critical and
unlock controls. `LockInv` prohibits two distinct processes in those controls
and requires the lock to be held whenever one exists.

## Observable Interface

Expose exactly:

- Variables: `pc`, `lock`
- Actions: `l0(self)`, `l1(self)`, `cs(self)`, `l2(self)`, `proc(self)`
- Operators: `ProcSet`, `Init`, `Next`, `Spec`, `TypeOK`, `lockcs(i)`,
  `LockInv`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[abstract lock model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/locks_auxiliary_vars/Lock.tla)
and [auxiliary-variable artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/locks_auxiliary_vars/README.md).
