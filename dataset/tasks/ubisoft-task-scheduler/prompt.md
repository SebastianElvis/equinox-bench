# Natural-language formalization task

## Model

Model a cooperative multithreaded task scheduler with migrating scheduler
ownership, worker execution, delayed tasks, explicit wakeups, and atomic
task signals. User threads append work to a multi-producer front queue. At
most one worker holds the scheduler role and moves work into a
multi-consumer ready queue; all workers execute ready tasks.

## State

`TaskIDs`, `WorkerThreadIDs`, and `UserThreadIDs` are finite identifier sets;
`NULL` is a sentinel and `ExecTarget` is the required executions per task.
`TaskPool` contains reusable task identifiers. `Tasks` stores each task's
status, wait choice, and execution count. `WorkerThreads` and `UserThreads`
store control state and a local task identifier.

`FrontQueue` and `ReadyQueue` are sequences; `WaitingQueue` is the set of
delayed tasks. `IsFrontSignaled` and `IsReadySignaled` are consumable
notification flags, `IsSchedulerTaken` is the exclusive scheduler-role flag,
and `UserSignalCount` counts task signals sent but not consumed. Initially all
tasks are free and pending with count zero, threads are idle, queues and
waiting set are empty, flags are false, and the signal count is zero.

## Shared-memory interaction

Task records have `status`, `do_wait`, and `exec_count`; thread records have
`state` and `task_id`. The `Set` and `Arr` helper families update record fields
and sequence or function entries. `TaskNew`, `WorkerThreadNew`, and
`UserThreadNew` construct initial records. `Perms` provides symmetry
permutations.

Task status is atomically changed among pending, waiting, ready, and signaled.
A signal dominates a wakeup and combines wakeup with durable notification.
Pushing onto an empty front queue leads to a separate front-signal step.
Only the scheduler role consumes front and waiting work and produces ready
work.

## Transitions

The `UserPushTaskFront` family appends a prepared task and, when needed,
signals the front queue. The `UserPostTask` family takes a task from
`TaskPool`, chooses immediate or delayed posting, and starts that push.
`UserWakeupTask` atomically makes an eligible nonsignaled task ready and
requeues it when it was waiting. `UserSignalTask` atomically marks an
eligible task signaled, increments `UserSignalCount`, and requeues a waiting
task. `User(uid)` combines all user actions.

`SchedEnter` acquires the unique scheduler role. `SchedCheckWaiting`
nondeterministically processes an expired waiting task or moves toward front
processing or waiting. `SchedCheckFront` consumes one front item, placing a
normal delayed post in `WaitingQueue` or an immediate, woken, or signaled task
in `ReadyQueue`. `SchedWaitFront` decides whether to sleep or exit based on
ready work; `SchedWaitFrontSignal` consumes a wake condition and retries.
`SchedExit` releases the role before `SchedSignalReady` notifies workers.
`Sched(wid)` combines these phases.

`WorkerEnter` joins execution while another worker schedules.
`WorkerExecuteStart` takes the ready-queue head or waits.
`WorkerExecuteWait` consumes a ready notification and retries role election.
`WorkerExecuteOne` executes its local task, consumes a pending task signal,
increments the execution count, resets the task, returns it to `TaskPool`,
and continues as a worker. `Worker(wid)` combines these phases.
`NextUser`, `NextWorker`, and `Next` select a participant action.

## Faults

There are no crashes, task deletion, queue bounds, lost atomic signals, or
weak-memory effects. Deadlines are abstract nondeterministic expirations, and
notification flags permit the documented spurious wakeup behavior.

## Fairness

`Spec` permits stuttering and strongly requires both aggregate user progress
and aggregate worker-or-scheduler progress.

## Properties

`SinglePlaceInvariant` requires a task to occur in at most one of the free
pool, front queue, ready queue, or a worker's local slot; transient overlap
with `WaitingQueue` is intentionally excluded. `TotalInvariant` contains that
condition. `TerminalProperty` requires eventual permanent quiescence: every
task has executed `ExecTarget` times and returned to the pool, all queues and
signal counts are empty, notification flags are clear, and one worker remains
parked in the scheduler role.

## Observable Interface

Expose exactly:

- Constants: `ExecTarget`, `NULL`, `TaskIDs`, `WorkerThreadIDs`,
  `UserThreadIDs`
- Variables: `TaskPool`, `Tasks`, `WorkerThreads`, `IsReadySignaled`,
  `ReadyQueue`, `UserThreads`, `UserSignalCount`, `IsFrontSignaled`,
  `FrontQueue`, `IsSchedulerTaken`, `WaitingQueue`
- User actions: `UserPushTaskFrontDo(uid, tid)`,
  `UserPushTaskFrontStart(uid)`, `UserPushTaskFrontSignal(uid)`,
  `UserPushTaskFront(uid)`, `UserPostTaskImpl(uid, tid, DoWait)`,
  `UserPostTaskNoWait(uid, tid)`, `UserPostTaskWait(uid, tid)`,
  `UserPostTask(uid)`, `UserWakeupTask(uid)`, `UserSignalTask(uid)`,
  `User(uid)`
- Scheduler actions: `SchedEnter(wid)`, `SchedCheckWaiting(wid)`,
  `SchedCheckFront(wid)`, `SchedWaitFront(wid)`,
  `SchedWaitFrontSignal(wid)`, `SchedExit(wid)`,
  `SchedSignalReady(wid)`, `Sched(wid)`
- Worker actions: `WorkerEnter(wid)`, `WorkerExecuteStart(wid)`,
  `WorkerExecuteWait(wid)`, `WorkerExecuteOne(wid)`, `Worker(wid)`
- Operators: `Perms`, `TaskVars`, `WorkerVars`, `UserVars`, `FrontVars`,
  `SchedVars`, `SetWait(v, b)`, `SetState(v, b)`, `SetStatus(v, b)`,
  `SetTaskID(v, b)`, `SetExecCount(v, b)`, `ArrLen(s)`, `ArrLast(s)`,
  `ArrIsEmpty(s)`, `ArrPopHead(s)`, `ArrSet(i, v, s)`,
  `ArrSetLast(v, s)`, `ArrAppend(v, s)`, `ArrSetWait(i, v, s)`,
  `ArrSetState(i, v, s)`, `ArrSetStatus(i, v, s)`,
  `ArrSetTaskID(i, v, s)`, `ArrSetExecCount(i, v, s)`, `TaskNew`,
  `WorkerThreadNew`, `UserThreadNew`, `Init`, `NextWorker`, `NextUser`,
  `Next`, `TerminalProperty`, `SinglePlaceInvariant`, `TotalInvariant`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases Ubisoft's pinned
[TaskScheduler formal model](https://github.com/ubisoft/task-scheduler/blob/77e74e7b3e3c783d9c47955deadf158fcc183f39/tla/TaskScheduler.tla),
[TLA+ artifact guide](https://github.com/ubisoft/task-scheduler/blob/77e74e7b3e3c783d9c47955deadf158fcc183f39/tla/README.md),
and [scheduler architecture documentation](https://github.com/ubisoft/task-scheduler/blob/77e74e7b3e3c783d9c47955deadf158fcc183f39/README.md).
