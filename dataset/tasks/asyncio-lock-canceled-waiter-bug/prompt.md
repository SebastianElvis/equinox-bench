# Natural-language formalization task

## Model

Model the historical Python asyncio lock variant in which cancellation is
restricted to tasks already waiting for the lock. A canceled waiter remains
in the ordered waiter sequence, reproducing the documented stale-waiter
deadlock.

## State

`taskStates` maps every member of `Tasks` to `running`, `acquired`, `waiting`,
`wakeup`, `canceled`, or `done`. `lockState` is `locked` or `unlocked`, and
`waiters` is an ordered task sequence. Initially every task is running, the
lock is unlocked, and `waiters` is empty.

## Shared-memory interaction

A running task acquires immediately only if no task is marked for wakeup, the
waiter sequence is empty, and the lock is unlocked. Otherwise it becomes
waiting and is appended to the sequence.

Release unlocks and completes the holder. It marks the first noncanceled
waiter for wakeup when one exists but does not remove waiter entries. The
woken task later acquires and removes itself. Cancellation changes a waiting
task to canceled without removing its sequence entry.

## Transitions

The next-state relation chooses a task and performs waiting-only cancellation,
historical acquisition, release, wakeup completion, or the termination
stutter enabled after all tasks are done or canceled. A running task faced
with an unlocked lock and a sequence containing only canceled entries still
takes the waiting branch and appends itself.

The candidate `Init` must admit the same initial states as the source
instance's inherited `Init` operator, and the candidate `Next` must implement
the same transition relation as the source `Next`.

## Faults

Only waiting tasks may be canceled. There are no holder cancellations,
crashes, timeouts, dynamic tasks, or weak-memory effects. Retention of
canceled waiter entries is the intentional defect: it can leave the lock
unlocked while every remaining running acquirer is forced to wait.

## Fairness

For every task, acquisition, release, and wakeup are weakly fair. Cancellation
is not fair. The specification permits ordinary stuttering.

## Properties

Type correctness and mutual exclusion must hold. Termination requires every
task eventually to be done or canceled. The lock-progress property requires a
locked state eventually to become unlocked; this removes the holder-cancel
failure from the previous variant but does not prevent the stale-waiter
deadlock while already unlocked.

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
[step-two asyncio lock model](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/asyncio-lock/step2.tla),
its inherited [historical lock behavior](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/asyncio-lock/step1.tla),
and [iterative bug report](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/asyncio-lock/README.md).
