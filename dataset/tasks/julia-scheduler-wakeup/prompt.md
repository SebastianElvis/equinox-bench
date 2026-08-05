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

Use the concrete bounded instance from the source. `O11` contains workers
1, 2, and 3. `O7` places worker 1 in pool A and workers 2 and 3 in pool B.
`O3` gives pool A no initial tasks to produce and pool B two tasks to
produce.

## State

Expose the exact source variables `V5`, `V3`, `V2`, `V4`, and `V1`.

For every thread, `V5` is either `running` or `sleeping`. For every thread,
`V3` is one of `run`, `recheck`, `park`, and `parked`. `V2` is the shared
running-worker count. For every pool, `V4` counts tasks that were inserted
but not consumed. For every pool, `V1` counts tasks that may still be
produced.

Initially, every thread is running at control state `run`, the running count is
the number of threads, every queue is empty, and each pool's remaining
production count comes from `O3`.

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

`A5` chooses a running thread and a pool with remaining production work.
It reduces that pool's `V1` count, adds one task to its `V4`, and applies
the pool-local wake policy atomically. `O14(p)` calls `A9(p)` when
`O2(p)` holds; otherwise it leaves the wake-related state unchanged.
`A9(p)` chooses exactly one sleeping worker in pool `p`, marks it running,
increases `V2`, and moves it from `parked` to `run` when needed.

`A1` chooses a running worker whose own pool queue is nonempty and removes
one task from that queue.

`A6` moves a running worker from `run` to `recheck` and publishes its
state as sleeping. `A7` handles a nonempty own-pool queue by
returning the worker to running state at `run`. `A8` handles an
empty own-pool queue by moving the worker to `park` while keeping its published
sleep state.

`A3` handles a worker at `park` that is still sleeping. It reduces
`V2` and moves the worker to `parked`. `A4` handles a worker at `park`
that a producer already marked running. It applies the worker's matching
pre-park decrement and returns the worker to `run`.

`Next` is the choice of `A5`, `A1`, `A6`,
`A7`, `A8`, `A3`, and `A4`. It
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

`O13` constrains all variables to the source's finite state types and bounds.
`O6` requires that every pool with a nonempty queue has at least one
worker in that pool that is not blocked at `parked`. `A2` means that all
queues are empty and all production counts are zero. The supplied checker must
also find no deadlock in the concrete instance.

## Observable Interface

Expose exactly these source names. The candidate behavior entry points are
`Init` and `Next`:

- Concrete instance operators: `O11`, `O7`, `O3`
- Variables and tuple: `V5`, `V3`, `V2`, `V4`, `V1`, `vars`
- Set and count operators: `O8`, `O12(p)`, `O5`, `O10(acc, S)`,
  `O4`
- State predicates: `O1(t)`, `O9`, `O13`, `Init`
- Wake operators and actions: `O2(p)`, `A9(p)`, `O14(p)`
- Main actions: `A5`, `A1`, `A6`, `A7`,
  `A8`, `A3`, `A4`, `Next`
- Specification and properties: `Spec`, `A2`, `O6`

Do not rename or omit any listed variable, action, or operator. You may add
helper operators and auxiliary variables.

## Deliverables

Write an executable module named `Solution` in direct TLA+. It must
support the concrete bounded instance and the safety and deadlock checks
described above.
