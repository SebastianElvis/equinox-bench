# Natural-language formalization task

## Model

Specify a bounded lock-free skip list with epoch-based memory reclamation.
Threads may insert, remove, find, or run garbage collection on a finite set of
keys. Compare-and-swap contention is nondeterministic. Retry counts, skip-list
levels, epochs, and nested read depth are bounded by supplied parameters.

Each thread uses one CPU reader slot. A thread whose identifier is also a CPU
identifier uses that CPU. Every other thread uses one fixed CPU chosen
deterministically from `Cpus`, the least CPU for numeric identifiers. Threads that
share a CPU also share its reader-depth and epoch record. This represents a
kernel operation interrupted by another skip-list operation on the same CPU.

## State

Track four sets of keys:

- `V7` holds the logically present keys;
- `V13` holds the soft-deleted keys whose bottom link is still present;
- `V10` holds the physically unlinked keys on the retired list; and
- `V1` holds the retired keys whose upper links are fully removed.

`V11` maps each key to its retirement epoch. A key that was never retired has
retirement epoch zero. `V2` is the bounded global epoch, a number. `V8` maps
each CPU to its nested read depth. `V9` maps each CPU to the epoch captured by
its outermost read section. It is zero before the first capture, and it keeps
its value when the read section ends. Five functions from threads hold the
per-thread state:

- `V4` holds the current operation, one value of `O23`;
- `V5` holds the operation key; initially it is one fixed key chosen
  deterministically from `Keys`, the least key for numeric keys, and it keeps
  the last key when the operation finishes;
- `V6` holds the control phase, one value of `O24`;
- `V3` holds the level, a number; and
- `V12` holds the retry count, a number.

The model uses keys as stand-ins for node instances. Therefore an old retired
node and a newly inserted node may have the same key. Do not require the
retired set to be disjoint from the present or soft-deleted sets.

## Shared-memory interaction

All threads share the logical key sets, retirement metadata, global epoch, and
per-CPU reader slots. Each modeled transition is one atomic control-flow step.
Compare-and-swap success or failure decides how competing operations
interleave. A nested operation on the same CPU updates the same reader-depth
slot as its interrupted outer operation.

## Initial state

The general initial state has no present, soft-deleted, retired, or fully
unlinked keys. The global epoch starts at one. Every CPU is outside a read
section, and every thread is idle with zero retry and level counters.

Also provide the source remove-only initial scenario. It starts with the same
fixed key that initializes `V5` present, and otherwise uses the same initial
values.

## Transitions

### Read sections and epochs

Starting any operation enters the caller's CPU read section. A start step is
enabled only when the thread is idle and the depth of its CPU is below
`MaxReadDepth`. The start step sets `V4` to `"insert"`, `"remove"`, `"find"`, or `"gc"`.
It chooses any key of `Keys` and sets `V5` to it.
It increases the nested depth. When the old depth was zero, it captures the
current global epoch in `V9`. When the entry is nested, it keeps the outer
operation's epoch. It sets `V12` to 0. Starting an insert or a find sets `V3`
to 0. Starting a remove or a garbage collection sets `V3` to `MaxLevels`.
Finishing an operation returns the thread to idle, sets `V4` to `"none"`,
sets `V3` and `V12` to 0, keeps `V5`, and decreases the shared CPU depth.

The epoch work uses the state before the step. The advance condition holds
when every CPU is one of these cases:

- the CPU is the caller's CPU and its depth is at most one;
- the CPU depth is zero; or
- the CPU's captured epoch is at least the current global epoch.

Every remove success and every garbage-collection step increases `V2` by one,
capped at `MaxEpoch`, whenever the advance condition holds. Otherwise these
steps keep `V2` unchanged. No other step changes `V2`.

The reclaim epoch is the global epoch after the advance in the same step
minus `EpochLag`, or zero when that epoch is not greater than `EpochLag`.
Reclamation is allowed when every CPU is one of these cases:

- the CPU is the caller's CPU and its depth is at most one;
- the CPU depth is zero; or
- the CPU's captured epoch is strictly greater than the reclaim epoch.

A key in `V1` is eligible exactly when its `V11` value is positive and its
`V11` value plus `EpochLag` is at most the global epoch after the advance in
the same step. When reclamation is allowed, the step removes every eligible
key from `V10` and `V1`. When reclamation is not allowed, the step removes no
key. Reclamation never changes `V11`.

### Insert

An insert enters a read section at `"insert_find"`. At `"insert_find"`, the
insert fails and finishes if its key is in `V7` or `V13`. Otherwise it moves
to `"insert_link0"` and changes nothing else. At `"insert_link0"`, model
three steps:

- success: needs the key outside `V7` and `V13`; it adds the key to `V7`,
  moves to `"insert_link_upper"`, sets `V3` to 1, and keeps `V12`;
- compare-and-swap failure: needs `V12` below `MaxRetryTicks`; it increments
  `V12` and moves back to `"insert_find"`; or
- abort: needs `V12` equal to `MaxRetryTicks`; it finishes the operation.

At `"insert_link_upper"`, the insert finishes the bounded upper-level work and
returns in one step.

### Remove

A remove enters a read section at `"remove_find"`. At `"remove_find"`, the
remove fails and finishes if its key is not in `V7`. For a found key, it moves
to `"remove_mark"`, sets `V3` to `MaxLevels`, and sets `V12` to 0. Each mark
step at `"remove_mark"` needs `V3` above zero. It removes the key from `V7`
and adds it to `V13`, so marking makes the key soft-deleted. It sets `V12` to
0. When `V3` is 1, the mark step moves to `"remove_bottom"` and sets `V3` to
0. Otherwise it decreases `V3` by one and stays at `"remove_mark"`. A bounded
marking-failure branch restarts the whole remove scan only when its retry
counter is already at `MaxRetryTicks`; no marking action increments that
counter. That branch moves to `"remove_find"`, sets `V12` to 0, and keeps
`V3`.

At `"remove_bottom"`, model these steps:

- success: needs the key in `V13`. It removes the key from `V13` and adds it
  to `V10` and `V1`. It sets the key's `V11` value to the global epoch before
  the advance. It then does the epoch advance and reclamation, and finishes
  the operation. For this step only, the eligible set uses `V1` and `V11` as
  they were before the step, so the key retired in this step is eligible only
  through an earlier retirement record. The step removes the eligible keys
  from `V10` and `V1` after it adds the new key;
- another thread already won: needs the key outside `V13`; it finishes the
  operation without retiring the key again;
- compare-and-swap failure: needs the key in `V13` and `V12` below
  `MaxRetryTicks`; it increments `V12` and stays at `"remove_bottom"`; or
- restart: needs the key in `V13` and `V12` equal to `MaxRetryTicks`; it moves
  to `"remove_find"`, sets `V12` to 0, and keeps `V3` and the key sets.

### Find and garbage collection

A find runs inside a read section at `"find_scan"`. It has two steps. Each
step finishes the operation. The normal step changes nothing else and is
always enabled. The assisting step needs `V13` to be nonempty. It retires one
fixed key of `V13`, chosen deterministically from `V13` alone, the least key
for numeric keys. It does not use `V5` to choose the key. It removes that key
from `V13`, adds it to `V10` and `V1`, and sets its `V11` value to the current
`V2`. The assisting step does not advance `V2` and does not reclaim.

Garbage collection runs inside a read section at `"gc_scan"`. Model one full
scan as one bounded transition. When `V5` is in `V13`, the step retires `V5`:
it removes `V5` from `V13`, adds it to `V10` and `V1`, and sets its `V11`
value to the global epoch before the advance. When `V5` is not in `V13`, the
step leaves `V13`, `V10`, `V1`, and `V11` unchanged before the epoch work.
The step then does the epoch advance and reclamation. For this step, the
eligible set uses `V1` and `V11` after the retirement. Finally it finishes
the operation and leaves the read section.

## Faults

There are no process crashes or memory-allocation failures. Nondeterministic
compare-and-swap failure models interference from another thread. Bounded
retry exhaustion models the implementation's abort or full-operation restart
paths. Interrupt re-entry is represented by nested operations sharing one CPU
reader slot.

## Fairness

Provide an ordinary behavior with no fairness and a fair behavior that weakly
fairly schedules each thread's complete operation step. Also provide the
remove-only fair behavior based on the remove-only initial scenario and the
remove transition subset.

## Properties

Check that logically present and soft-deleted keys are disjoint, and that every
fully unlinked key is retired. Every active CPU reader must have a nonzero
captured epoch. Under fairness, every active operation eventually returns to
idle. The remove-only checks require bottom removal and all remove operations
to finish, and reject an execution that remains forever in the remove-mark
phase.

`O23` is `{"none", "insert", "remove", "find", "gc"}`. `O24` is
`{"idle", "insert_find", "insert_link0", "insert_link_upper",
"remove_find", "remove_mark", "remove_bottom", "find_scan", "gc_scan"}`.
`O50` is the complete type invariant. `O51(t)` selects the CPU of `t` as
described above. `O5(t)` and `O8(t)` enter and exit its read section.
`O12(t)` clears its operation, phase, level, and retry state;
`O11(t)` also exits its read section. `O38(t)` resets one retry counter, and
`O48(t)` increments it up to the bound.

`O3(callerCpu)` tests epoch advance. `O4(callerCpu, epoch)` tests reclamation.
`O25(epoch)` returns fully unlinked keys old enough to reclaim.
`O2(callerCpu)` performs bounded epoch advance and removes that set when safe.
`O39(k)` retires and fully unlinks `k`. `O15` is the remove-only initial
state. `O40` is the fair general behavior, and `O41` is the fair remove-only
behavior. `O46`, `O13`, `O22`, and `O49` state present/tomb disjointness,
fully-unlinked inclusion, reader-epoch safety, and tomb/retired disjointness.
The configs do not check `O49`. `O6`, `O7`, `O1`, `O26`, `O36`, and `O35` are
the epoch-bound, eventual-idle, active-operation, bottom-remove,
remove-operation, and no-mark-livelock temporal properties.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Cpus`, `EpochLag`, `Keys`, `MaxEpoch`, `MaxLevels`, `MaxReadDepth`, `MaxRetryTicks`, `Threads`
- Variables: `V1`, `V10`, `V11`, `V12`, `V13`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O11(t)`, `O12(t)`, `O13`, `O15`, `O2(callerCpu)`, `O22`, `O23`, `O24`, `O25(epoch)`, `O26`, `O3(callerCpu)`, `O35`, `O36`, `O38(t)`, `O39(k)`, `O4(callerCpu, epoch)`, `O40`, `O41`, `O46`, `O48(t)`, `O49`, `O5(t)`, `O50`, `O51(t)`, `O6`, `O7`, `O8(t)`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
