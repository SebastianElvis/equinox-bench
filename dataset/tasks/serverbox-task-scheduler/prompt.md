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

`V6` contains tasks available for another post. `V7` maps every task
to its status, wait choice, and execution count. `V11` and
`V9` map thread identifiers to their control phases and current task.

`V1` is the multi-producer, single-consumer queue from users to the
scheduler role. `V5` is the single-producer, multi-consumer queue from
the scheduler role to workers. `V10` is the scheduler-owned set of
tasks waiting for nondeterministic deadline expiry.

`V2` and `V3` model the two signal variables.
`V4` records ownership of the scheduler role.
`V8` counts task signals that users have sent but workers have not
yet consumed.

Initially all tasks are free and pending, all threads are idle, queues and
signals are empty, the scheduler role is free, and every execution count is
zero.

## Communication

A user first changes task state and then publishes the task to `V1`.
The front signal is raised when a push changes the front queue from empty to
nonempty. Waking or signaling a task may cause another front-queue delivery so
the scheduler can remove it from `V10` and make it ready.

The scheduler role drains waiting and front tasks into `V5`. A waiting
task becomes ready after nondeterministic deadline expiry. The scheduler sends
the ready signal only after releasing the scheduler role. Workers consume the
ready signal, pop tasks, execute them, consume any task signal, update the
execution count, and return completed tasks to `V6`.

## Transitions

Keep the source role and internal phase boundaries.

- `A5(uid)` posts a free task either immediately or with a wait.
- `A8(uid)` requests early execution of an existing task.
- `A7(uid)` atomically requests early execution and records a
  signal for the task.
- `A4(uid)` chooses one user operation and completes its split phases.
- `A3(wid)` covers scheduler-role acquisition, deadline checks, front-queue
  processing, waiting, role release, and ready signaling.
- `A9(wid)` covers entry into worker mode, ready-queue polling, signal
  waiting, and one task execution.

`A1` chooses a user thread. `A2` chooses a worker thread acting
in either the worker or scheduler role. `Next` chooses either branch.

## Faults

Do not model crashes, task exceptions, allocation failure, signal corruption,
queue corruption, cancellation, or weak memory. Deadline expiry and thread
scheduling are nondeterministic. Atomic status changes and signal delivery
must keep the source action boundaries.

## Fairness

`Spec` permits stuttering. It applies strong fairness to `A1` and to
`A2`.

## Properties

`O28` requires each task to appear in at most one executable
place among the free pool, front queue, ready queue, and worker-local current
task. The scheduler waiting set is excluded because a wakeup may temporarily
put a waiting task in both the waiting set and front queue. `O32`
is the configured safety invariant.

`O31` states that eventually and permanently every task is back
in the pool with exactly `ExecTarget` executions, all signals and queues are
empty, no user signal is unconsumed, and one worker is waiting while holding
the scheduler role.

## Observable Interface

Expose exactly:

- Constants: `ExecTarget`, `NULL`, `TaskIDs`, `WorkerThreadIDs`,
  `UserThreadIDs`
- Variables: `V6`, `V7`, `V11`, `V3`,
  `V5`, `V9`, `V8`, `V2`,
  `V1`, `V4`, `V10`
- Actions: `A5(uid)`, `A8(uid)`,
  `A7(uid)`, `A4(uid)`, `A3(wid)`, `A9(wid)`, `A1`,
  `A2`
- Operators: `O14`, `Init`, `Next`, `Spec`, `O31`,
  `O28`, `O32`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
Preserve the exact observable names and action parameters. Auxiliary helpers
are allowed.
