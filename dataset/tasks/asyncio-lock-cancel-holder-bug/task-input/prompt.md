# Natural-language formalization task

## Model

Model the historical Python asyncio lock with a fixed set `Tasks`. Each task
attempts to acquire and release the lock once, but cancellation may occur in
any task state, including while the task holds the lock.

## State

`V2` maps every task to one of the distinguished states `running`,
`acquired`, `waiting`, `wakeup`, `canceled`, or `done`. `V1` is either
`locked` or `unlocked`. `V3` is the ordered task sequence used by lock
acquisition and wakeup. Initially all tasks are running, the lock is unlocked,
and the waiter sequence is empty.

## Shared-memory interaction

While any task is marked for wakeup, no running task can attempt to acquire.
Otherwise, a running task acquires immediately when the waiter sequence is
empty and the lock is unlocked. If either condition fails, it becomes waiting
and is appended to `V3`.

Release unlocks the lock and marks the holder done. It filters the waiter
sequence conceptually to find the first waiter that is not canceled and marks
that task for wakeup, but it leaves the sequence itself unchanged. A woken
task later locks the lock, becomes acquired, and removes itself from the
waiter sequence.

## Transitions

The next-state relation chooses a task and either attempts acquisition,
releases an acquired lock, completes a wakeup, cancels the task, or takes the
designated termination stutter step. Cancellation has no state precondition
and changes only the chosen task to `canceled`. The termination stutter is
enabled once every task is done or canceled.

The corresponding source action signatures are `A1(task)`,
`A4(task)`, `A5(task)`, `A2(task)`, and nullary `A3`.

## Faults

Cancellation is the modeled fault and may strike a running, waiting, woken,
acquired, done, or already canceled task. In particular, canceling an acquired
task does not unlock the lock or wake a waiter, so the documented deadlock is
an intended behavior of this buggy variant.

## Fairness

For every task, acquisition, release, and wakeup are weakly fair. Cancellation
is not fair. The specification permits ordinary stuttering.

## Properties

`O1` says every task is done or canceled. `O2` requires every locked state
eventually to become unlocked. `O3` prohibits two acquired tasks. `O4`
requires eventual `O1`. `O5` restricts task and lock states. The finite
configuration omits `O2` because holder cancellation can violate it.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Tasks`, `acquired`, `canceled`, `done`, `locked`, `running`, `unlocked`, `waiting`, `wakeup`
- Variables: `V1`, `V2`, `V3`
- Actions: `A1(task)`, `A2(task)`, `A3`, `A4(task)`, `A5(task)`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `O5`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
