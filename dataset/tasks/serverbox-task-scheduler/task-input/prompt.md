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

Each value in `V7` is a record with fields `"status"`, `"do_wait"`, and
`"exec_count"`. The `"status"` field holds one of four string values:

- `"pending"`: the task is not ready and not waiting. Every task starts in
  this status and returns to it after each execution.
- `"waiting"`: the scheduler role put the task in `V10` to wait for its
  deadline.
- `"ready"`: the task can execute. The scheduler role or a user wakeup sets
  this status.
- `"signaled"`: a user signaled the task. This status is stronger than
  `"ready"` and also lets the task execute.

The `"do_wait"` field holds the wait choice. It is `FALSE` initially. A user
sets it to `TRUE` or `FALSE` when the user posts the task. A worker sets it to
`NULL` after it executes the task. The `"exec_count"` field holds the number
of completed executions. It is 0 initially.

Each value in `V9` and `V11` is a record with fields `"state"` and
`"task_id"`. The `"task_id"` field holds the current task of the thread, or
`NULL` when the thread has no current task. The `"state"` field of a user
thread in `V9` holds one of three string values:

- `"idle"`: the user thread has no operation in progress.
- `"push_front"`: the user thread changed the status of a waiting task and
  must still push that task to `V1` (`A6(uid)`).
- `"push_front_signal"`: the user thread pushed a task to an empty `V1` and
  must still raise the front signal (`A6(uid)`).

The `"state"` field of a worker thread in `V11` holds one of ten string
values. The worker holds the scheduler role in every value from
`"sched_check_waiting"` to `"sched_exit"`:

- `"idle"`: the worker has no role. It can take the scheduler role or enter
  worker mode.
- `"sched_check_waiting"`: the worker expires one waiting task, or moves on
  to the front queue.
- `"sched_check_front"`: the worker pops tasks from `V1`.
- `"sched_wait_front"`: the worker checks whether `V5` is empty. If `V5` is
  empty, the worker waits for the front signal. Otherwise, it releases the
  role.
- `"sched_wait_front_signal"`: the worker waits for the front signal or for a
  nonempty `V10`, then consumes the front signal.
- `"sched_exit"`: the worker releases the scheduler role.
- `"sched_signal_ready"`: the worker raises the ready signal after it
  releases the role.
- `"worker_execute"`: the worker polls `V5` for a task.
- `"worker_wait"`: `V5` was empty. The worker waits for the ready signal,
  consumes it, and returns to `"idle"`.
- `"worker_execute_one"`: the worker executes the task in its `"task_id"`
  field.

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

Expose exactly these required names and signatures.

- Constants: `ExecTarget`, `NULL`, `TaskIDs`, `UserThreadIDs`, `WorkerThreadIDs`
- Variables: `V1`, `V10`, `V11`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1`, `A2`, `A3(wid)`, `A4(uid)`, `A5(uid)`, `A6(uid)`, `A7(uid)`, `A8(uid)`, `A9(wid)`
- Operators: `Init`, `Next`, `O1(v, s)`, `O10(i, v, s)`, `O11(i, v, s)`, `O12(i, v, s)`, `O13`, `O14`, `O15(wid)`, `O16(wid)`, `O17(wid)`, `O18(wid)`, `O19(wid)`, `O2(s)`, `O20`, `O21(wid)`, `O22(wid)`, `O23(v, b)`, `O24(v, b)`, `O25(v, b)`, `O26(v, b)`, `O27(v, b)`, `O28`, `O29`, `O3(s)`, `O30`, `O31`, `O32`, `O33(uid, tid, DoWait)`, `O34(uid, tid)`, `O35(uid, tid)`, `O36(uid, tid)`, `O37(uid)`, `O38(uid)`, `O39`, `O4(s)`, `O40`, `O41(wid)`, `O42(wid)`, `O43(wid)`, `O44(wid)`, `O45`, `O46`, `O5(s)`, `O6(i, v, s)`, `O7(i, v, s)`, `O8(v, s)`, `O9(i, v, s)`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
Preserve the exact observable names and action parameters. Auxiliary helpers
are allowed.
