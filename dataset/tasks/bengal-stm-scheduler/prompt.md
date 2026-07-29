# Natural-language formalization task

## Model

Model a scheduler for software transactions. The scheduler predicts each
transaction's read and write footprint, blocks incompatible transactions with
dependency edges, admits ready transactions, publishes successful writes as
version increments, refines an inaccurate footprint, and parks or wakes a
transaction whose retry predicate is false.

Use the finite set `Txns`. `MaxInc` bounds resubmission incarnations, `MaxVer`
bounds each variable version, and `AbortsEnabled` controls modeled failures.
Runtime variable identities are records with a raw value and either a parent
raw value or the distinct `NoParent` marker. The supplied footprint module
defines reads, updates, under-approximation, validation, compatibility, and
coverage.

Each transaction has an actual footprint, a logged footprint, and a declared
base footprint. An under-approximated declared footprint is incompatible with
everything. The safety scenario contains three transactions: one has a
data-dependent declared/actual mismatch, one is a conflicting writer, and one
is a reader-writer bystander.

## State

Per transaction, track execution `status`, dependency `tally`, outgoing
dependency records `unsubs`, downstream presence `hasDown`, completion count,
incarnation, declared footprint, publication state, duplicate-publication
state, the exactly-once cascade condition, dropped execute-fiber detection, and
per-fiber version snapshots.

Track one submission workflow per transaction with its phase, plain or
immediate-retry mode, remaining scan targets, current target, dependency-edge
direction, and the result of the current edge-membership check.

Use two execute-fiber slots per transaction and two unsubscribe-cascade slots
per owner. Scheduler-wide state contains active transactions, the graph
semaphore holder, and versions. Retry state contains parked transactions, the
retry semaphore holder, three sweep slots per submitting transaction, dropped
sweep and truncated wake flags, and the two park-time check results.

Initially every transaction has a fresh, not-scheduled incarnation with zero
tally and no edges. Each plain submission starts at the first reset phase.
There are no active, executing, cascading, parked, or sweeping transactions;
both semaphores are free; all versions and completion counts are zero.

## Shared-memory interaction

One model step represents one operation on one shared reference or map. A
single-operation semaphore region may be one guarded step. A subscription's
tally increment, edge insertion, and downstream flag update form one step,
but the earlier edge-membership check remains separate. Submission scans use
a fixed target order while external transitions may interleave between scan
steps.

A submitted transaction resets its tally and downstream flag outside the graph
semaphore, then acquires the semaphore. It records itself as scheduled and
active, scans existing active transactions, and adds dependency edges for
incompatible footprints. A plain submission waits downstream of an existing
peer. An immediate dirty resubmission may reverse the dependency direction to
avoid starvation. Readiness is tested before releasing the graph semaphore.

The admission action atomically requires scheduled status and zero tally under
the graph semaphore. An admitted fiber takes a version snapshot. Its commit
outcome is determined by its retry predicate and by whether its declared
footprint covers its logged accesses. A successful commit increments versions
for its writes. A coverage failure refines the declared footprint and starts a
fresh immediate-retry incarnation. Completion removes the transaction from the
active set, completes its shared signal at most once, and starts at most one
unsubscribe cascade for that incarnation.

An unsubscribe cascade drains frozen dependency edges one at a time. An edge
tagged with an old target incarnation does not decrement the new incarnation's
tally. A zero tally may start an execute fiber. The cascade then clears its
slot.

A retrying fiber acquires the retry semaphore. It first scans active
transactions for a conflicting transaction, then checks whether a logged read
has already become stale. This order is required. If neither check requires
immediate resubmission, it inserts itself into the parked map. Every submission
starts a retry sweep. A sweep acquires the retry semaphore, snapshots the
parked set, skips its own submitting transaction, and wakes each incompatible
parked transaction through a fresh incarnation.

## Transitions

Keep the exact source action names and parameters:

- Submission actions: `SubmitReset1(t)`, `SubmitReset2(t)`,
  `SubmitAcquire(t)`, `SubmitSetScheduled(t)`, `SubmitInsertActive(t)`,
  `SubmitScanPick(t)`, `SubmitScanCheck(t)`, `SubmitSubCheck(t)`,
  `SubmitSubApply(t)`, `SubmitReadiness(t)`, `SubmitRelease(t)`, and
  `SubmitAbort(t)`.
- Execute actions: `ExecAdmit(t, s)`, `ExecSnapshot(t, s)`,
  `ExecCommit(t, s)`, `ExecCommitFail(t, s)`, `ExecRegComplete(t, s)`,
  `ExecSpawnUnsub(t, s)`, `ExecComplete(t, s)`, `ExecResubInit(t, s)`,
  `ExecResubTruncate(t, s)`, `ExecResubDone(t, s)`,
  `ExecResubAbort(t, s)`, `ExecErrRegComplete(t, s)`,
  `ExecErrSpawnUnsub(t, s)`, `ExecErrComplete(t, s)`,
  `ExecParkAcq(t, s)`, `ExecParkScan(t, s)`, `ExecParkStale(t, s)`, and
  `ExecParkInsert(t, s)`.
- Cascade actions: `UnsubDrain(o, u)` and `UnsubClear(o, u)`.
- Sweep actions: `SweepAcquire(t, k)`, `SweepWake(t, k)`, and
  `SweepRelease(t, k)`.
- `Terminating` stutters only after all selected transactions complete or a
  bounded wake is truncated.

`Next` selects one enabled action. `Spec` starts with `Init` and permits
stuttering.

## Faults

When `AbortsEnabled` is true, a plain submission may abort, a commit may fail
before publication, and dirty-resubmission dispatch may fail. Error recovery
may register completion again and request another unsubscribe cascade; the
active-set removal is idempotent and the per-incarnation cascade condition must
reject a duplicate cascade. The supplied safety config disables these fault
injections. Caller abandonment and cancellation are outside this model.

## Fairness

The specification adds no fairness condition. Deadlock checking is enabled in
the supplied config. Legitimate complete states have the explicit
`Terminating` stuttering action, so another terminal state is a protocol
deadlock.

## Properties

`TypeOK` checks key state domains. `TallyNonNegative` prevents dependency
counts below zero. `ContractC` requires incompatible declared footprints not
to overlap in their execute windows. `NoDoubleExec` forbids two admitted
fibers for one transaction. `NoExecOnCompleted` prevents re-execution after
completion. `CompletionAtMostOnce` and `NoDoublePublish` forbid duplicate
completion and duplicate publication. `NoDroppedSpawn` requires the two
execute slots to cover every reachable spawn. `BoundsNeverBind` requires that
no wake or sweep behavior is silently removed by finite slot bounds.

`StateConstraint` bounds each tally from minus two through four and each
version by `MaxVer`. Its lower tally bound is deliberately weaker than
`TallyNonNegative`, so the constraint does not enforce the invariant.

## Observable Interface

Expose exactly:

- Constants: `Txns`, `MaxInc`, `MaxVer`, `AbortsEnabled`, `NoParent`
- Variables: `status`, `tally`, `unsubs`, `hasDown`, `completedCount`, `inc`,
  `declared`, `publishedInc`, `doublePub`, `cascadeFired`, `droppedSpawn`,
  `snap`, `submitPc`, `submitMode`, `scanPending`, `curTarget`, `curDir`,
  `curContained`, `exec`, `unsubW`, `active`, `graphSem`, `version`, `parked`,
  `retrySem`, `sweep`, `droppedSweep`, `truncatedWake`, `parkChk`
- All parameterized actions listed in Transitions, plus `Terminating`
- Operators: `Init`, `Next`, `Spec`, `StateConstraint`, `TypeOK`,
  `TallyNonNegative`, `InExecWindow(t)`, `ContractC`, `NoDoubleExec`,
  `NoExecOnCompleted`, `NoDroppedSpawn`, `CompletionAtMostOnce`,
  `NoDoublePublish`, and `BoundsNeverBind`

The footprint dependency must also expose `FP(reads, updates)`,
`FPU(reads, updates)`, `EmptyFootprint`, `CombinedIds(f)`,
`CombinedRawIds(f)`, `UpdateRawIds(f)`, `ReadRawIds(f)`, `MergeWith(f, g)`,
`AsymCompat(f, g)`, `IsCompatible(f, g)`, `Covers(declared, actual)`, and
`Validated(f)`.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. You may include a
local helper module for the footprint operators. Preserve all required names
and action parameters. The supplied finite config selects three transactions,
two variables, two resubmission incarnations, version bound six, and disabled
fault injection.

## Source record
This task is grounded only in the pinned Bengal STM
[scheduler root](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/specs/scheduler/Scheduler.tla),
[footprint module](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/specs/common/Footprint.tla),
[finite config](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/specs/scheduler/Scheduler.cfg),
[verification report](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/specs/README.md),
and [architecture document](https://github.com/Entrolution/bengal-stm/blob/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/docs/architecture.md).
