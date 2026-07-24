# Natural-language formalization task

## Model

Model the native Linux queued spinlock. Use a nonempty finite set `CPUS`, a
positive integer `MAX_NODES`, and a natural-number bound `PENDING_LOOPS`.
Each modeled thread is a pair of a CPU and a nesting level from 1 through
`MAX_NODES`. Nesting levels represent task, soft-interrupt, hard-interrupt, and
non-maskable-interrupt style contexts. Each level addresses one queued lock, so
threads on different CPUs but the same level contend for the same lock.

The model is the native, non-paravirtual path. Atomic read-modify-write
operations are single state transitions. Do not add architecture-specific weak
memory, sleeping, cancellation, or paravirtual behavior.

## State

For each lock level, `qspinlock` stores a record with Boolean `locked` and
`pending` fields plus `tail_idx` and `tail_cpu`. A zero lock has both flags
false, tail index zero, and a distinguished `NoCPU` value outside `CPUS`.

For each CPU-level pair, `mcs_lock` stores a queue node with a `next` pointer, a
Boolean local `locked` flag, and a natural-number nesting count. The null node
is the pair of `NoCPU` and zero.

`priority` maps each CPU to its currently active nesting level and initially
maps every CPU to level one. A thread is enabled only when its level is at
least the CPU's current priority. `ret_trylock` records the Boolean result of
the internal try-lock call. `pc` records the control phase of each thread.
Procedure stacks and procedure-local values may be auxiliary state.

Initially every queued lock is zero, every MCS node is unlinked, unlocked, and
has count zero, every try-lock result is false, and every thread is ready to
start one lock-use cycle.

## Shared-memory interaction

The fast path atomically compares the whole queued-lock value with zero and, on
success, replaces it with the locked value. A failed fast path continues with
the previously observed value.

The slow path first waits for an observed pending-only handover, but performs
at most `PENDING_LOOPS` bounded checks. If it observes contention in the
pending or tail fields, it queues immediately. Otherwise it atomically records
the old lock value and sets `pending`. If the old value had neither pending nor
tail contention, it waits for the owner when needed, then atomically clears
pending and sets locked. If contention appeared and this thread was the one
that introduced pending, it clears pending before joining the queue.

The queue path increments the CPU's nesting count, selects the corresponding
per-CPU MCS node, resets that node's link and local lock flag, and retries the
whole-lock try-lock once. If that retry fails, it atomically publishes itself
as the encoded tail and remembers the old tail. With a predecessor, it links
itself through the predecessor's `next` field and waits on its own local flag.

The queue head waits until both the global locked and pending fields are clear.
If it is still the only queue node, it atomically clears the tail while taking
the lock. Otherwise it sets the global locked field, waits until its successor
is linked when necessary, and wakes that successor by setting the successor's
local flag. Leaving the queue decrements the CPU's nesting count.

Unlock clears only the global `locked` field. Queue handover is performed by
the acquiring queue head, so unlock does not carry an MCS node.

## Transitions

Expose the source-compatible composite actions below. Their internal phases
must preserve the operation order and atomic boundaries described above.

- `spin_lock(self)` covers the initial whole-lock compare-and-exchange, the
  fast-path decision, and entry into the slow path.
- `spin_unlock(self)` clears the locked field and returns to its caller.
- `spin_trylock(self)` succeeds only when the whole lock is zero, replacing it
  with the locked value and recording the Boolean result.
- `spin_lock_slowpath(self)` covers bounded pending waiting, pending ownership,
  MCS enqueue, head acquisition, successor wake-up, and node release.
- `thread(self)` enters its nesting priority, calls the lock action, enters one
  critical-section phase, calls unlock, restores the previous priority, and
  repeats.

`Next` chooses one enabled thread and one enabled phase from these composite
actions. `Spec` starts with `Init`, allows stuttering, and applies weak fairness
to every thread's `thread`, `spin_lock`, `spin_unlock`, `spin_trylock`, and
`spin_lock_slowpath` actions.

## Faults

There are no crashes, cancellation, timeouts, CPU hotplug, paravirtual lock
stealing, or malformed queue pointers. Interrupt-style nesting is represented
only by the per-CPU priority levels and node counts.

## Fairness

For every CPU-level thread, weak fairness applies separately to the thread
cycle and to each composite lock procedure. The bounded pending wait is
required because an unbounded compare-and-exchange or pending-handover loop
cannot guarantee forward progress.

## Properties

`TypeInv` requires every queued lock and MCS node to have the record types
described above. `ExclInv` requires that two different CPUs at the same lock
level are never both in their critical-section phase.

Also expose the source progress diagnostics `LockAny` and `LockAll`. They state,
respectively, that some waiting thread eventually reaches its critical section
and that each CPU has some nesting-level thread that eventually reaches its
critical section. The supplied config checks `TypeInv` and `ExclInv`; the two
progress diagnostics are not enabled by that config.

## Observable Interface

Expose exactly these required symbols:

- Constants: `CPUS`, `MAX_NODES`, `PENDING_LOOPS`, `defaultInitValue`
- Variables: `qspinlock`, `mcs_lock`, `priority`, `ret_trylock`, `pc`
- Actions: `spin_lock(self)`, `spin_unlock(self)`, `spin_trylock(self)`,
  `spin_lock_slowpath(self)`, `thread(self)`
- Operators: `Init`, `Next`, `Spec`, `TypeInv`, `ExclInv`, `LockAny`,
  `LockAll`, `ProcessEnabled(self)`, `LockVal(l, p, i, c)`, `ZERO_VAL`,
  `LOCKED_VAL`, `PENDING_VAL`, `NODE_ZERO`, `THREADS`, `Lock(self)`,
  `McsNode(p, i)`, `ProcSet`, and `Perms`

Auxiliary control, stack, and local-procedure variables are allowed. They may
not change the projected behavior of the required variables and actions.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. Preserve
all required names and action parameters. The supplied finite constants use
three CPUs, one nesting level, and one pending-loop iteration.

## Source record
This task uses the pinned
[qspinlock TLA+ model](https://github.com/rs3lab/kernel-tla/blob/c8aff149b069ec39e1f676166bcd6285b222c227/qspinlock.tla).
The operational description comes from the official Linux
[qspinlock implementation comments](https://github.com/torvalds/linux/blob/81d3dc9a349b1e61d77106bbb05a6e6dd29b9d5e/kernel/locking/qspinlock.c),
the generic
[fast-path and unlock header](https://github.com/torvalds/linux/blob/81d3dc9a349b1e61d77106bbb05a6e6dd29b9d5e/include/asm-generic/qspinlock.h),
and the exact changes that
[bounded pending handover](https://github.com/torvalds/linux/commit/6512276d97b160d90b53285bd06f7f201459a7e3),
[removed the slow-path retry loop](https://github.com/torvalds/linux/commit/59fb586b4a07b4e1a0ee577140ab4842ba451acd),
and
[removed the queue-head retry loop](https://github.com/torvalds/linux/commit/c61da58d8a9ba9238250a548f00826eaf44af0f7).
