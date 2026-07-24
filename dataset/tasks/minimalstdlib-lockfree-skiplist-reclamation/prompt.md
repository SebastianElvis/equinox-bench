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

- logically present keys;
- soft-deleted keys whose bottom link is still present;
- physically unlinked keys on the retired list; and
- retired keys whose upper links are fully removed.

For each key, track its retirement epoch. Track the bounded global epoch. For
each CPU, track nested read depth and the epoch captured by its outermost read
section. For each thread, track the current operation, key, control phase,
level, and retry count.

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

Also provide the upstream remove-only initial scenario. It starts with one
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
marking failure restarts the whole remove scan.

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

## Observable Interface

Expose constants `Keys`, `Threads`, `Cpus`, `MaxLevels`, `MaxRetryTicks`,
`MaxEpoch`, `EpochLag`, and `MaxReadDepth`. Expose variables `present`, `tomb`,
`retired`, `fullyUnlinked`, `retiredAt`, `globalEpoch`, `readerDepth`,
`readerEpoch`, `pc`, `op`, `opKey`, `level`, and `retryTick`.

Expose nullary operators `vars`, `PcStates`, `Ops`, `TypeOK`, `Init`,
`InitRemoveScenario`, `Next`, `Spec`, `SpecFair`, `SpecRemoveFair`,
`StateConsistency`, `FullyUnlinkedSubsetRetired`, `TombDisjointFromRetired`,
`InterruptReentrancySafe`, `EventuallyIdle`, `ActiveOpsEventuallyFinish`,
`RemoveBottomEventuallyIdle`, `RemoveOpsEventuallyFinish`,
`RemoveNoMarkLivelock`, and `EpochBounded`.

Expose unary operators `cpu_of(t)`, `TickRetry(t)`, `ResetRetry(t)`,
`EnterRead(t)`, `ExitRead(t)`, `FinishOpCore(t)`, `FinishOp(t)`,
`CanAdvanceEpoch(callerCpu)`, `ReclaimableNodes(epoch)`,
`AdvanceAndReclaim(callerCpu)`, `RetireKey(k)`, `InsertFindReject(t)`,
`InsertFindMiss(t)`, `InsertLink0Success(t)`, `InsertLink0Fail(t)`,
`InsertLink0Abort(t)`, `InsertUpperFinish(t)`,
`RemoveFindMissOrSoftDeleted(t)`, `RemoveFindHit(t)`,
`RemoveMarkProgress(t)`, `RemoveMarkGotoRetry(t)`,
`RemoveBottomSuccess(t)`, `RemoveBottomStolenByOther(t)`,
`RemoveBottomRetryContinue(t)`, `RemoveBottomRetryRestart(t)`,
`FindScanNoAssist(t)`, `FindScanAssist(t)`, `GcStep(t)`, `ThreadStep(t)`, and
`RemoveThreadStep(t)`.

Expose binary operators `CanReclaim(callerCpu, epoch)`, `StartInsert(t, k)`,
`StartRemove(t, k)`, `StartFind(t, k)`, and `StartGc(t, k)`.

Auxiliary state is allowed, but it must not change visible behavior.

## Deliverables

Write an executable `Solution.tla` module for this state machine.

## Source record
- https://github.com/stephanfr/minimalstdlib/blob/2602e4eb394ce4644a4d50c786228a18ffe01a3b/tlaplus/lockfree_skiplist/README.md
- https://github.com/stephanfr/minimalstdlib/blob/2602e4eb394ce4644a4d50c786228a18ffe01a3b/tlaplus/lockfree_skiplist/LockfreeSkiplist.tla
- https://github.com/stephanfr/minimalstdlib/blob/2602e4eb394ce4644a4d50c786228a18ffe01a3b/include/lockfree/skiplist
