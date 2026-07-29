# Natural-language formalization task

## Model

Model the sleep and wake handshake used by Julia's task scheduler. A finite set
of worker threads is divided into thread pools. Each worker consumes tasks only
from its own pool. A running worker may also produce a task for any pool,
including a different pool.

The wake policy scans the target pool and wakes at most one worker whose
published sleep state says that it is sleeping. The model must preserve the
important order of the consumer protocol: publish the sleeping state, check the
queue again, reduce the running-worker count, and then park.

Use the concrete bounded instance from the source. `Threads` contains workers
1, 2, and 3. `Pool` places worker 1 in pool A and workers 2 and 3 in pool B.
`Inject0` gives pool A no initial tasks to produce and pool B two tasks to
produce.

## State

Expose the exact source variables `st`, `pc`, `nrun`, `queue`, and `inject`.

For every thread, `st` is either `running` or `sleeping`. For every thread,
`pc` is one of `run`, `recheck`, `park`, and `parked`. `nrun` is the shared
running-worker count. For every pool, `queue` counts tasks that were inserted
but not consumed. For every pool, `inject` counts tasks that may still be
produced.

Initially, every thread is running at control state `run`, the running count is
the number of threads, every queue is empty, and each pool's remaining
production count comes from `Inject0`.

## Shared-memory interaction

All actions are atomic and use sequentially consistent interleavings. Workers
publish their own sleep state and control state. Producers read the sleep state
of workers in the target pool. All workers share the pool queues and the
running-worker count.

A producer must not use the global running-worker count to decide that no wake
is needed. That count may lag behind a worker's published sleep state, and it
does not show whether the target pool has an available worker.

## Transitions

Expose the exact source actions listed below.

`Produce` chooses a running thread and a pool with remaining production work.
It reduces that pool's `inject` count, adds one task to its `queue`, and applies
the pool-local wake policy atomically. `Wakeup(p)` calls `WakeOne(p)` when
`CanWakeIn(p)` holds; otherwise it leaves the wake-related state unchanged.
`WakeOne(p)` chooses exactly one sleeping worker in pool `p`, marks it running,
increases `nrun`, and moves it from `parked` to `run` when needed.

`Consume` chooses a running worker whose own pool queue is nonempty and removes
one task from that queue.

`SleepBegin` moves a running worker from `run` to `recheck` and publishes its
state as sleeping. `SleepRecheckAbort` handles a nonempty own-pool queue by
returning the worker to running state at `run`. `SleepRecheckEmpty` handles an
empty own-pool queue by moving the worker to `park` while keeping its published
sleep state.

`ParkCommit` handles a worker at `park` that is still sleeping. It reduces
`nrun` and moves the worker to `parked`. `ParkRaced` handles a worker at `park`
that a producer already marked running. It applies the worker's matching
pre-park decrement and returns the worker to `run`.

`Next` is the choice of `Produce`, `Consume`, `SleepBegin`,
`SleepRecheckAbort`, `SleepRecheckEmpty`, `ParkCommit`, and `ParkRaced`. It
also permits a stuttering step when every pool queue is empty.

The candidate `Init` must implement the source `Init` state predicate. The
candidate `Next` must implement the source `Next` action over the same
observable variables.

## Faults

Do not model crashes, task loss, duplicated tasks, weak memory, fences, or
condition-variable implementation details. The model intentionally abstracts
those details. A worker may remain asleep when no task is queued; this is valid
quiescence rather than a deadlock failure.

## Fairness

`Spec` starts with `Init`, permits stuttering through `Next`, and applies weak
fairness to the aggregate `Next` action over all state variables.

## Properties

`TypeOK` constrains all variables to the source's finite state types and bounds.
`NoLostWakeup` requires that every pool with a nonempty queue has at least one
worker in that pool that is not blocked at `parked`. `Done` means that all
queues are empty and all production counts are zero. The supplied checker must
also find no deadlock in the concrete instance.

## Observable Interface

Expose exactly these source names. The candidate behavior entry points are
`Init` and `Next`:

- Concrete instance operators: `Threads`, `Pool`, `Inject0`
- Variables and tuple: `st`, `pc`, `nrun`, `queue`, `inject`, `vars`
- Set and count operators: `Pools`, `ThreadsOf(p)`, `N`, `SumOver(acc, S)`,
  `Inject0Total`
- State predicates: `Blocked(t)`, `QueueEmpty`, `TypeOK`, `Init`
- Wake operators and actions: `CanWakeIn(p)`, `WakeOne(p)`, `Wakeup(p)`
- Main actions: `Produce`, `Consume`, `SleepBegin`, `SleepRecheckAbort`,
  `SleepRecheckEmpty`, `ParkCommit`, `ParkRaced`, `Next`
- Specification and properties: `Spec`, `Done`, `NoLostWakeup`

Do not rename or omit any listed variable, action, or operator. You may add
helper operators and auxiliary variables.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. It must
support the concrete bounded instance and the safety and deadlock checks
described above.

## Source record
This prompt paraphrases Julia's pinned
[scheduler wakeup documentation](https://github.com/JuliaLang/julia/blob/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1/doc/src/devdocs/scheduler-wakeup.md),
[concrete model](https://github.com/JuliaLang/julia/blob/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1/doc/src/devdocs/scheduler-wakeup/MCFixed.tla),
[checker configuration](https://github.com/JuliaLang/julia/blob/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1/doc/src/devdocs/scheduler-wakeup/MCFixed.cfg),
and [scheduler model](https://github.com/JuliaLang/julia/blob/e9f1de4f6903c359ca0ecd506cbab7ae12998aa1/doc/src/devdocs/scheduler-wakeup/SchedulerWake.tla).
