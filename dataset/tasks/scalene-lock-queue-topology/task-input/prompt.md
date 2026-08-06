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

`V4` maps each lock to `free`, `worker`, or `out`. `V5` maps each worker
to `idle` or `holding`. `V3` records whether the output thread is `idle`,
`acquiring`, `critical`, or `releasing`. `V2` is the next lock index that the
output thread will try to acquire. `V1` counts completed handler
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

Expose `A6(w)` and `A7(w)` for a worker's one-lock
processing cycle. Expose `A5`, `A2`,
`A3`, and `A4` for the ordered output cycle.
Expose `A1` for one lock-independent handler insertion. `Next` is the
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

`O6` constrains all state values to the types described above.
`O4` requires each holding worker's lock to be owned by a worker,
never by the output thread. `O2` requires `A1` to be
enabled whenever its artificial bound has not been reached.
`O5` requires an acquiring output thread eventually to enter
its critical section. The finite configuration also enables TLC deadlock
checking.

## Observable Interface

Expose exactly these source names and arities:

- Constants: `N`, `MaxHandler`
- Variables: `V4`, `V5`, `V3`, `V2`, `V1`
- Actions: `A6(w)`, `A7(w)`, `A5`,
  `A2`, `A3`, `A4`, `A1`
- Operators: `O3`, `vars`, `Init`, `Next`, `O1`, `Spec`, `O6`,
  `O4`, `O2`, `O5`

Auxiliary state and helper operators are allowed, but they must not change the
projected behavior of the required state and actions.

## Deliverables

Write an executable module named `Solution` in direct TLA+. Keep the
required observable names and action parameters. The module must load under
SANY and run with the supplied finite constants and properties.
