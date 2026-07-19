# Buffered two-thread mutual exclusion

## Model

`Thread` contains exactly two distinct threads. `None` is a model value outside
`Thread`. `MaxRound` is a positive integer. Each thread repeatedly performs a
bounded Peterson-style acquisition over a shared intent flag per thread and a
shared victim register.

Stores use x86-TSO-style per-thread FIFO buffers. The supplied `TSO` module
defines the permitted write-record shapes through `Write(Thread)` and basic constructors, but a
submission may define equivalent helpers.

## State

Use these exact public type aliases:

```tla
Phase == {"outside", "storeIntent", "storeVictim", "fence",
          "readIntent", "readVictim", "check", "critical"}
MaybeThread == Thread \cup {None}
WriteRecord ==
    [kind : {"intent"}, owner : Thread, flagValue : BOOLEAN] \cup
    [kind : {"victim"}, victimValue : Thread]
```

All phase names and write `kind` fields are the exact quoted strings shown in
this prompt and the supplied `TSO` module. `None` is the supplied model value,
not the string `"None"`.

Expose exactly:

- `phase`, mapping each thread to `outside`, `storeIntent`, `storeVictim`,
  `fence`, `readIntent`, `readVictim`, `check`, or `critical`;
- `memoryIntent`, the shared Boolean intent flag of each thread;
- `memoryVictim`, either a thread or `None`;
- `buffer`, a FIFO sequence of pending write records for each thread;
- `seenIntent`, each thread's most recently loaded other-thread intent;
- `seenVictim`, each thread's most recently loaded victim value;
- `attempts` and `completed`, bounded counters per thread.

An intent write has kind `intent`, an owner in `Thread`, and a Boolean value.
A victim write has kind `victim` and a value in `Thread`. Buffers contain only
these records.

## Communication and memory

A store appends to the issuing thread's buffer and does not immediately change
shared memory. `Flush(p)` removes only the oldest record in `p`'s buffer and
applies it to the corresponding shared location. Flushes of different threads
may interleave arbitrarily. Writes are never lost, duplicated, or reordered
within one buffer.

The full fence is local: a thread may pass it only when its own buffer is
empty. Loads in this protocol occur after that fence. They snapshot shared
memory into `seenIntent` and `seenVictim`; later flushes do not retroactively
change those snapshots.

## Transitions

Expose these actions with exact signatures:

- `Begin(p)` starts another round from `outside` when `attempts[p]` is below
  `MaxRound`, increments `attempts[p]`, and moves to `storeIntent`.
- `BufferIntent(p)` appends a true intent write owned by `p`.
- `BufferVictim(p)` appends a victim write whose value is `p`.
- `Flush(p)` applies and removes the oldest buffered write of `p`.
- `PassFence(p)` advances only from `fence` with an empty local buffer.
- `ReadIntent(p)` snapshots the other thread's shared intent flag.
- `ReadVictim(p)` snapshots the shared victim register.
- `TryEnter(p)` enters `critical` exactly when the saved other intent is false
  or the saved victim is not `p`; otherwise it returns to `readIntent` to
  refresh both snapshots.
- `ExitCritical(p)` leaves `critical`, appends a false intent write owned by
  `p`, and increments `completed[p]`.

Arguments outside `Thread` must be rejected. No action changes another
thread's program phase, snapshots, or counters. A terminal phase is not added;
after `MaxRound` completions the thread remains outside.

## Faults

There are no crashes, Byzantine behavior, lost writes, spontaneous memory
changes, or buffer-capacity failures.

## Fairness

Use weak fairness for each thread's program progress and strong fairness for
flushing each thread's nonempty buffer. Fairness does not permit a fence to
bypass pending stores.

## Properties

`TypeOK` gives exact types. `Safety` implies mutual exclusion, counter balance,
the maximum buffer bound of three records per thread, and phase/counter
consistency. `Liveness` says every thread eventually completes `MaxRound`
acquisitions under the declared fairness.

## Observable Interface

Required operators are `Init`, `Next`, `Spec`, `TypeOK`, `Safety`,
`Liveness`, and `StateConstraint`. Required variables and actions must retain
the names and signatures above. Auxiliary state is permitted.

## Deliverables

Submit `Solution.tla`, `Solution.cfg`, and `submission.json`, plus any declared
local helper modules. Direct TLA+ and PlusCal are both accepted.
