# Natural-language formalization task

## Model

Model the historical Python asyncio lock after the canceled-waiter fix.
Cancellation remains restricted to waiting tasks, and canceled entries remain
in the waiter sequence, but they no longer prevent immediate acquisition of
an otherwise available lock.

## State

`taskStates` maps each member of `Tasks` to `running`, `acquired`, `waiting`,
`wakeup`, `canceled`, or `done`. `lockState` is `locked` or `unlocked`.
`waiters` preserves waiter order and may retain canceled tasks. Initially all
tasks are running, the lock is unlocked, and the sequence is empty.

## Shared-memory interaction

A running task may acquire immediately when no task is currently marked for
wakeup, the lock is unlocked, and every task named in `waiters` is canceled.
Otherwise it becomes waiting and is appended.

Release unlocks and completes the holder, marking the first noncanceled waiter
for wakeup without changing the sequence. A woken task subsequently acquires,
locks the lock, and removes itself from `waiters`. Cancellation changes only a
waiting task to canceled and retains its waiter entry.

## Transitions

The next-state relation chooses a task and performs the fixed acquisition,
waiting-only cancellation, inherited release, inherited wakeup completion, or
the termination stutter enabled after all tasks are done or canceled. The
essential semantic change from the buggy variant is that an empty sequence is
not required for immediate acquisition: a sequence whose entire range is
canceled is also admissible.

The candidate `Init` must admit the same initial states as the source
instance's inherited `Init` operator, and the candidate `Next` must implement
the same transition relation as the source `Next`.

## Faults

Only waiting tasks may be canceled. There are no holder or post-wakeup
cancellations, crashes, timeouts, dynamic tasks, or weak-memory effects.
Canceled entries remain stale by design but are ignored by the fixed
acquisition guard.

## Fairness

For every task, fixed acquisition, release, and wakeup are weakly fair.
Cancellation is not fair. The specification permits ordinary stuttering.

## Properties

Type correctness and mutual exclusion must hold. Lock progress requires every
locked state eventually to become unlocked. Termination requires every task
eventually to be done or canceled. Under the restricted cancellation model,
the all-canceled-waiters guard repairs the stale-waiter deadlock checked by
those properties.

## Observable Interface

Expose exactly:

- Constants: `Tasks`, `running`, `acquired`, `waiting`, `wakeup`, `canceled`,
  `done`, `locked`, `unlocked`
- Variables: `waiters`, `lockState`, `taskStates`
- Candidate semantic entry points: `Init`, `Next`
- Required specification operator: `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.
Auxiliary state and helper operators are allowed, but preserve the observable
interface exactly.

## Source record
This prompt paraphrases the pinned upstream
[step-three fixed asyncio lock model](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/asyncio-lock/step3.tla),
[preceding canceled-waiter variant](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/asyncio-lock/step2.tla),
and [documented bug and fix](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/asyncio-lock/README.md).
