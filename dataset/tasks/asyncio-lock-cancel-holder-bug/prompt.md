# Natural-language formalization task

## Model

Model the historical Python asyncio lock with a fixed set `Tasks`. Each task
attempts to acquire and release the lock once, but cancellation may occur in
any task state, including while the task holds the lock.

## State

`taskStates` maps every task to one of the distinguished states `running`,
`acquired`, `waiting`, `wakeup`, `canceled`, or `done`. `lockState` is either
`locked` or `unlocked`. `waiters` is the ordered task sequence used by lock
acquisition and wakeup. Initially all tasks are running, the lock is unlocked,
and the waiter sequence is empty.

## Shared-memory interaction

A running task may acquire immediately only when no task is already marked
for wakeup, the waiter sequence is empty, and the lock is unlocked. Otherwise
it becomes waiting and is appended to `waiters`.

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

The corresponding source action signatures are `Acquire(task)`,
`Release(task)`, `WakeUp(task)`, `Cancel(task)`, and nullary `Finished`.

## Faults

Cancellation is the modeled fault and may strike a running, waiting, woken,
acquired, done, or already canceled task. In particular, canceling an acquired
task does not unlock the lock or wake a waiter, so the documented deadlock is
an intended behavior of this buggy variant.

## Fairness

For every task, acquisition, release, and wakeup are weakly fair. Cancellation
is not fair. The specification permits ordinary stuttering.

## Properties

Type correctness restricts task and lock states. Mutual exclusion requires
that no two distinct tasks are acquired simultaneously. The termination
property requires eventual completion or cancellation of every task. The
separate unlock-progress property is intentionally not required by this
variant because holder cancellation can violate it.

## Observable Interface

Expose exactly:

- Constants: `Tasks`, `running`, `acquired`, `waiting`, `wakeup`, `canceled`,
  `done`, `locked`, `unlocked`
- Variables: `waiters`, `lockState`, `taskStates`
- Actions: `Acquire(task)`, `Release(task)`, `WakeUp(task)`, `Cancel(task)`,
  and nullary `Finished`
- Operators: `Init`, `Next`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.
Auxiliary state and helper operators are allowed, but preserve the observable
interface exactly.

## Source record
This prompt paraphrases the pinned upstream
[step-one asyncio lock model](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/asyncio-lock/step1.tla)
and [iterative bug report and design notes](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/asyncio-lock/README.md).
