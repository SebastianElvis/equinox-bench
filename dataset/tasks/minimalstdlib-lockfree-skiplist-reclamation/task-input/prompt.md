# Natural-language formalization task

## Model

Specify a bounded lock-free skip list with epoch-based memory reclamation.
Threads may insert, remove, find, or run garbage collection on a finite set of
keys. Compare-and-swap contention is nondeterministic. Retry counts, skip-list
levels, epochs, and nested read depth are bounded by supplied parameters.

Each thread uses one CPU reader slot. A thread whose identifier is also a CPU
identifier uses that CPU; any other thread may map to any CPU. Threads that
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
- `V5` holds the operation key; initially it is one fixed key chosen from
  `Keys`, and it keeps the last key when the operation finishes;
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

Also provide the source remove-only initial scenario. It starts with one
chosen key present and otherwise uses the same initial values.

## Transitions

### Read sections and epochs

Starting any operation enters the caller's CPU read section. Increase the
nested depth. When the old depth was zero, capture the current global epoch.
When the entry is nested, keep the outer operation's epoch. Finishing an
operation returns the thread to idle, clears its operation counters, and
decreases the shared CPU depth.

The caller may advance the global epoch when every CPU is one of these cases:

- the caller's own slot has no other nested reader;
- the slot is idle; or
- the slot's captured epoch is at least the current epoch.

Do not increase the epoch beyond the configured maximum.

A retired key is old enough to reclaim only after the configured epoch lag and
only after it is fully unlinked. Reclamation also requires every CPU to be the
caller-only slot, idle, or strictly newer than the reclaim epoch. Remove the
eligible keys from the retired and fully-unlinked sets.

### Insert

An insert enters a read section and scans for its key. It fails if the key is
already present or soft-deleted. Otherwise it tries to link level zero.
Nondeterministically model success or compare-and-swap failure. A failure
restarts the scan while retries remain and aborts at the retry bound. After a
successful bottom link, finish the bounded upper-level work and return.

### Remove

A remove enters a read section and scans for its key. It fails if the key is
not logically present. For a found key, mark upper levels from the configured
maximum down toward the bottom. Marking makes the key soft-deleted. A bounded
marking-failure branch restarts the whole remove scan only when its retry
counter is already at `MaxRetryTicks`; no marking action increments that
counter.

At the bottom link, model three cases:

- success: physically unlink the key, mark it fully unlinked, record its
  retirement epoch, then try epoch advance and reclamation;
- another thread already won: return without retiring the key again; or
- compare-and-swap failure: retry at the bottom, then restart the whole remove
  when the retry bound is reached.

### Find and garbage collection

A find runs inside a read section. It may finish normally or help unlink and
retire one soft-deleted key that it encounters.

Garbage collection runs inside a read section. Model one full scan as one
bounded transition. It may fully unlink and retire its chosen soft-deleted key,
then try to advance the epoch and reclaim all eligible retired keys before it
leaves the read section.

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
