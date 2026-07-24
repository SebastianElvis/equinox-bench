# Natural-language formalization task

## Model

Model the abstract task lifecycle of a distributed scheduler. `Task` is a
denumerable set of task identifiers. The supplied finite evaluation replaces
the denumerability test with a finite-set test and uses three tasks.

The lifecycle states used at this refinement level are `TASK_UNKNOWN`,
`TASK_REGISTERED`, `TASK_STAGED`, `TASK_ASSIGNED`, `TASK_PROCESSED`, and
`TASK_FINALIZED`.

## State

Use the exact variable `taskState`. It maps each member of `Task` to one
lifecycle state. Initially every task is unknown. Expose the tuple `vars` and
the state sets `UnknownTask`, `RegisteredTask`, `StagedTask`, `AssignedTask`,
`ProcessedTask`, and `FinalizedTask`.

## Communication

There are no explicit messages or channels. Scheduler operations coordinate
tasks by atomically changing the state of a nonempty set of task identifiers.

## Transitions

`RegisterTasks(T)` changes a nonempty subset of unknown tasks to registered.
`StageTasks(T)` changes registered tasks to staged. `DiscardTasks(T)` changes
registered or staged tasks directly to processed. `AssignTasks(T)` changes
staged tasks to assigned. `ReleaseTasks(T)` returns assigned tasks to staged.
`ProcessTasks(T)` changes assigned tasks to processed. `FinalizeTasks(T)`
changes processed tasks to finalized. Each action leaves every task outside
its argument unchanged.

`Terminating` is an unchanged step enabled when there are no assigned or
processed tasks. `Next` permits one of the parameterized lifecycle actions for
some subset of `Task`, or `Terminating`.

## Faults

Do not add workers, retries, crashes, message loss, or failure states. Release
is an ordinary scheduler choice. Discard is an abstract bypass from registered
or staged to processed.

## Fairness

For every task, apply strong fairness to processing that singleton task and
weak fairness to finalizing that singleton task. `Spec` combines `Init`, the
stuttering form of `Next`, and these fairness conditions.

## Properties

`TypeOk` requires `taskState` to map every task into the six allowed states.
`PermanentFinalization` says that reaching finalized is permanent.
`EventualDeallocation` says an assigned task eventually becomes staged or
processed. `EventualProcessing` says a task that is assigned infinitely often
eventually becomes processed. `EventualFinalization` says a processed task
eventually becomes finalized. `EventualQuiescence` gives the three stable
outcomes permitted after a task becomes registered.

## Observable Interface

Expose constant `Task`; variable `taskState`; operators `vars`,
`TP1Assumptions`, `TypeOk`, `Init`, `RegisterTasks(T)`, `StageTasks(T)`,
`DiscardTasks(T)`, `AssignTasks(T)`, `ReleaseTasks(T)`, `ProcessTasks(T)`,
`FinalizeTasks(T)`, `Terminating`, `Next`, `Fairness`, `Spec`,
`PermanentFinalization`, `EventualDeallocation`, `EventualProcessing`,
`EventualFinalization`, and `EventualQuiescence`; and the lifecycle-state and
state-set names described above.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Preserve the exact
observable names and action parameters. Auxiliary definitions are allowed but
must not change visible behavior.

## Source record
Grounded in the pinned [ArmoniK task-processing model](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/TaskProcessing1.tla),
[finite TLC configuration](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/TaskProcessing1.cfg),
and [project description](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/README.md).
