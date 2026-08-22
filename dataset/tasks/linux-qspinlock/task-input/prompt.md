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

For each lock level, `V15` stores a record with Boolean `A2` and
`pending` fields plus `tail_idx` and `tail_cpu`. A zero lock has both flags
false, tail index zero, and a distinguished `O11` value outside `CPUS`.

For each CPU-level pair, `V7` stores a queue node with a `V8` pointer, a
Boolean local `A2` flag, and a natural-number nesting count. The null node
is the pair of `O11` and zero.

`V13` maps each CPU to its currently active nesting level and initially
maps every CPU to level one. A thread is enabled only when its level is at
least the CPU's current priority. `V16` records the Boolean result of
the internal try-lock call. `V11` records the control phase of each thread.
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
itself through the predecessor's `V8` field and waits on its own local flag.

The queue head waits until both the global locked and pending fields are clear.
If it is still the only queue node, it atomically clears the tail while taking
the lock. Otherwise it sets the global locked field, waits until its successor
is linked when necessary, and wakes that successor by setting the successor's
local flag. Leaving the queue decrements the CPU's nesting count.

Unlock clears only the global `A2` field. Queue handover is performed by
the acquiring queue head, so unlock does not carry an MCS node.

## Transitions

Expose the source-compatible composite actions below. Their internal phases
must preserve the operation order and atomic boundaries described above.

- `A21(self)` covers the initial whole-lock compare-and-exchange, the
  fast-path decision, and entry into the slow path.
- `A24(self)` clears the locked field and returns to its caller.
- `A23(self)` succeeds only when the whole lock is zero, replacing it
  with the locked value and recording the Boolean result.
- `A22(self)` covers bounded pending waiting, pending ownership,
  MCS enqueue, head acquisition, successor wake-up, and node release.
- `A27(self)` enters its nesting priority, calls the lock action, enters one
  critical-section phase, calls unlock, restores the previous priority, and
  repeats.

`Next` chooses one enabled thread and one enabled phase from these composite
actions. `Spec` starts with `Init`, allows stuttering, and applies weak fairness
to every thread's `A27`, `A21`, `A24`, `A23`, and
`A22` actions.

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

`O19` requires every queued lock and MCS node to have the record types
described above. `O1` requires that two different CPUs at the same lock
level are never both in their critical-section phase.

Also expose the source progress diagnostics `O5` and `O4`. They state,
respectively, that some waiting thread eventually reaches its critical section
and that each CPU has some nesting-level thread that eventually reaches its
critical section. The supplied config checks `O19` and `O1`; the two
progress diagnostics are not enabled by that config.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `CPUS`, `MAX_NODES`, `PENDING_LOOPS`, `defaultInitValue`
- Variables: `V11`, `V13`, `V15`, `V16`, `V7`
- Actions: `A1(self)`, `A10(self)`, `A11(self)`, `A12(self)`, `A13(self)`, `A14(self)`, `A15(self)`, `A16(self)`, `A17(self)`, `A18(self)`, `A19(self)`, `A2(self)`, `A20(self)`, `A21(self)`, `A22(self)`, `A23(self)`, `A24(self)`, `A25(self)`, `A26(self)`, `A27(self)`, `A3(self)`, `A4(self)`, `A5(self)`, `A6(self)`, `A7(self)`, `A8(self)`, `A9(self)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14`, `O15(self)`, `O16`, `O17(val)`, `O18`, `O19`, `O2`, `O20`, `O21(self)`, `O22(self)`, `O3(self)`, `O4`, `O5`, `O6(l, p, i, c)`, `O7`, `O8(p, i)`, `O9(val)`, `Spec`, `null`

## Deliverables

Write an executable module named `Solution` in direct TLA+. Preserve
all required names and action parameters. The supplied finite constants use
three CPUs, one nesting level, and one pending-loop iteration.
