# Natural-language formalization task

## Model

Model a positive number `N` of background signal-queue workers, one main output
thread, and one signal handler. Worker identities and lock identities are the
integers from one through `N`. Each worker uses only its same-indexed lock. The
output thread acquires every worker lock in increasing index order. The signal
handler performs a lock-free insertion and never acquires these locks.

Use the natural number `MaxHandler` only to bound the number of handler firings
in the finite state space. The supplied configuration sets `N` to three and
`MaxHandler` to two.

## State

`owner` maps each lock to `free`, `worker`, or `out`. `wstate` maps each worker
to `idle` or `holding`. `ostate` records whether the output thread is `idle`,
`acquiring`, `critical`, or `releasing`. `onext` is the next lock index that the
output thread will try to acquire. `handlerRuns` counts completed handler
firings.

Initially every lock is free, every worker is idle, the output thread is idle,
the next lock index is one, and the handler count is zero.

## Shared-memory interaction

A worker can acquire only its own free lock and must release that same lock
before acquiring again. It never holds or waits for another worker's lock.

The output thread starts an acquisition cycle at lock one. It takes one free
lock at a time in increasing order and waits when the next lock is owned by a
worker. After all locks are owned by the output thread, it enters its critical
section. Its release step frees all locks that it owns and returns it to idle.

The signal handler changes only its bounded firing counter. Its ability to run
does not depend on any lock owner or thread state.

## Transitions

Expose `WorkerAcquire(w)` and `WorkerRelease(w)` for a worker's one-lock
processing cycle. Expose `OutputStart`, `OutputAcquire`,
`OutputEnterCritical`, and `OutputRelease` for the ordered output cycle.
Expose `HandlerFire` for one lock-independent handler insertion. `Next` is the
choice among these actions for an enabled worker or thread.

## Faults

There are no crashes, lost queue items, lock reentrancy steps, cancellation, or
worker-to-worker lock acquisition. Blocking is represented only by an action
being disabled while its required lock is owned by another thread.

## Fairness

Every holding worker is weakly fair for release. Output acquisition and entry
to the output critical section are strongly fair. Starting a new output cycle
is weakly fair. These conditions model a fair operating-system scheduler and
prevent a worker from starving an intermittently enabled output acquisition.

## Properties

`TypeOK` constrains all state values to the types described above.
`MutualExclusion` requires each holding worker's lock to be owned by a worker,
never by the output thread. `HandlerNeverBlocks` requires `HandlerFire` to be
enabled whenever its artificial bound has not been reached.
`OutputMakesProgress` requires an acquiring output thread eventually to enter
its critical section. The finite configuration also enables TLC deadlock
checking.

## Observable Interface

Expose exactly these source names and arities:

- Constants: `N`, `MaxHandler`
- Variables: `owner`, `wstate`, `ostate`, `onext`, `handlerRuns`
- Actions: `WorkerAcquire(w)`, `WorkerRelease(w)`, `OutputStart`,
  `OutputAcquire`, `OutputEnterCritical`, `OutputRelease`, `HandlerFire`
- Operators: `Locks`, `vars`, `Init`, `Next`, `Fairness`, `Spec`, `TypeOK`,
  `MutualExclusion`, `HandlerNeverBlocks`, `OutputMakesProgress`

Auxiliary state and helper operators are allowed, but they must not change the
projected behavior of the required state and actions.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. Keep the
required observable names and action parameters. The module must load under
SANY and run with the supplied finite constants and properties.

## Source record
This description is derived from the pinned Scalene
[TLA+ model](https://github.com/plasma-umass/scalene/blob/c2e9e17b2ae499cdcdf549a0f12862d8307634f5/formal/tla/Deadlock.tla),
[TLC configuration](https://github.com/plasma-umass/scalene/blob/c2e9e17b2ae499cdcdf549a0f12862d8307634f5/formal/tla/Deadlock.cfg),
and [formal README](https://github.com/plasma-umass/scalene/blob/c2e9e17b2ae499cdcdf549a0f12862d8307634f5/formal/README.md#2-deadlock-freedom--signal-safety--tladeadlocktla).
