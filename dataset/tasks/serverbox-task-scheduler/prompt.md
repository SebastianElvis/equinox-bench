# Natural-language formalization task

## Model

Model a cooperative task scheduler with a finite set of tasks, worker threads,
and user threads. Every task must execute exactly `ExecTarget` times. A worker
can temporarily own the single scheduler role; the role is not pinned to one
thread. Other workers execute tasks from a ready queue.

Users may post tasks for immediate execution or waiting, wake waiting tasks,
or atomically signal them. A signal combines wakeup with a task-visible flag so
that no intermediate wakeup state can race with task deletion.

## State

`TaskPool` contains tasks available for another post. `Tasks` maps every task
to its status, wait choice, and execution count. `WorkerThreads` and
`UserThreads` map thread identifiers to their control phases and current task.

`FrontQueue` is the multi-producer, single-consumer queue from users to the
scheduler role. `ReadyQueue` is the single-producer, multi-consumer queue from
the scheduler role to workers. `WaitingQueue` is the scheduler-owned set of
tasks waiting for nondeterministic deadline expiry.

`IsFrontSignaled` and `IsReadySignaled` model the two signal variables.
`IsSchedulerTaken` records ownership of the scheduler role.
`UserSignalCount` counts task signals that users have sent but workers have not
yet consumed.

Initially all tasks are free and pending, all threads are idle, queues and
signals are empty, the scheduler role is free, and every execution count is
zero.

## Communication

A user first changes task state and then publishes the task to `FrontQueue`.
The front signal is raised when a push changes the front queue from empty to
nonempty. Waking or signaling a task may cause another front-queue delivery so
the scheduler can remove it from `WaitingQueue` and make it ready.

The scheduler role drains waiting and front tasks into `ReadyQueue`. A waiting
task becomes ready after nondeterministic deadline expiry. The scheduler sends
the ready signal only after releasing the scheduler role. Workers consume the
ready signal, pop tasks, execute them, consume any task signal, update the
execution count, and return completed tasks to `TaskPool`.

## Transitions

Keep the source role and internal phase boundaries.

- `UserPostTask(uid)` posts a free task either immediately or with a wait.
- `UserWakeupTask(uid)` requests early execution of an existing task.
- `UserSignalTask(uid)` atomically requests early execution and records a
  signal for the task.
- `User(uid)` chooses one user operation and completes its split phases.
- `Sched(wid)` covers scheduler-role acquisition, deadline checks, front-queue
  processing, waiting, role release, and ready signaling.
- `Worker(wid)` covers entry into worker mode, ready-queue polling, signal
  waiting, and one task execution.

`NextUser` chooses a user thread. `NextWorker` chooses a worker thread acting
in either the worker or scheduler role. `Next` chooses either branch.

## Faults

Do not model crashes, task exceptions, allocation failure, signal corruption,
queue corruption, cancellation, or weak memory. Deadline expiry and thread
scheduling are nondeterministic. Atomic status changes and signal delivery
must keep the source action boundaries.

## Fairness

`Spec` permits stuttering. It applies strong fairness to `NextUser` and to
`NextWorker`.

## Properties

`SinglePlaceInvariant` requires each task to appear in at most one executable
place among the free pool, front queue, ready queue, and worker-local current
task. The scheduler waiting set is excluded because a wakeup may temporarily
put a waiting task in both the waiting set and front queue. `TotalInvariant`
is the configured safety invariant.

`TerminalProperty` states that eventually and permanently every task is back
in the pool with exactly `ExecTarget` executions, all signals and queues are
empty, no user signal is unconsumed, and one worker is waiting while holding
the scheduler role.

## Observable Interface

Expose exactly:

- Constants: `ExecTarget`, `NULL`, `TaskIDs`, `WorkerThreadIDs`,
  `UserThreadIDs`
- Variables: `TaskPool`, `Tasks`, `WorkerThreads`, `IsReadySignaled`,
  `ReadyQueue`, `UserThreads`, `UserSignalCount`, `IsFrontSignaled`,
  `FrontQueue`, `IsSchedulerTaken`, `WaitingQueue`
- Actions: `UserPostTask(uid)`, `UserWakeupTask(uid)`,
  `UserSignalTask(uid)`, `User(uid)`, `Sched(wid)`, `Worker(wid)`, `NextUser`,
  `NextWorker`
- Operators: `Perms`, `Init`, `Next`, `Spec`, `TerminalProperty`,
  `SinglePlaceInvariant`, `TotalInvariant`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.
Preserve the exact observable names and action parameters. Auxiliary helpers
are allowed.

## Source record
This task is grounded in the pinned Serverbox
[TaskScheduler model](https://github.com/Gerold103/serverbox/blob/1845eb09c528f131e25b7c250ef5d390a2078701/tla/TaskScheduler.tla),
[finite configuration](https://github.com/Gerold103/serverbox/blob/1845eb09c528f131e25b7c250ef5d390a2078701/tla/TaskScheduler.cfg), and
[production scheduler documentation](https://github.com/Gerold103/serverbox/blob/1845eb09c528f131e25b7c250ef5d390a2078701/src/mg/sch/README.md).
