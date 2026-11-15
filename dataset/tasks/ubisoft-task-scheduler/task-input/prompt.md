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
`V6` contains reusable task identifiers. `V7` stores each task's
status, wait choice, and execution count. `V11` and `V9`
store control state and a local task identifier.

`V1` and `V5` are sequences; `V10` is the set of
delayed tasks. `V2` and `V3` are consumable
notification flags, `V4` is the exclusive scheduler-role flag,
and `V8` counts task signals sent but not consumed. Initially all
tasks are free and pending with count zero, threads are idle, queues and
waiting set are empty, flags are false, and the signal count is zero.

Each task record in `V7` has exactly the fields `"status"`, `"do_wait"`, and
`"exec_count"`. The `"status"` field is one of these strings:

- `"pending"`: the task is free or posted and has no wakeup or signal.
- `"waiting"`: the scheduler role put the task in the delayed set `V10`.
- `"ready"`: a wakeup or the scheduler role made the task ready to run.
- `"signaled"`: a task signal arrived and a worker has not consumed it.

The `"do_wait"` field holds the wait choice of the last post. It is `FALSE`
initially, a Boolean after a post, and `NULL` after an execution. The
`"exec_count"` field holds the number of completed executions of the task.

Each thread record in `V9` and `V11` has exactly the fields `"state"` and
`"task_id"`. The `"task_id"` field holds the local task identifier or
`NULL`. A new thread record has state `"idle"` and task identifier `NULL`.

The `"state"` field of a user thread record in `V9` is one of these strings:

- `"idle"`: the user thread is free for a post, a wakeup, or a signal.
- `"push_front"`: `A8` or `A7` found the task waiting and stored its
  identifier. The next step of the `A6` family appends that task to `V1`.
- `"push_front_signal"`: a push found `V1` empty. The push changes only the
  `"state"` field, so `"task_id"` keeps its value. The next step of the `A6`
  family sets `V2` and resets the thread record to a new record.

A post from `A5` sets `"do_wait"` and appends the task to `V1` in one step. A
push onto a nonempty `V1` resets the thread record to a new record. A wakeup
or signal on a task that is not waiting leaves the user thread `"idle"`.

The `"state"` field of a worker thread record in `V11` is one of these
strings:

- `"idle"`: the worker is between rounds and can try for the scheduler role.
- `"sched_check_waiting"`: `O17` took the role, or `O22` retried. `O16` is
  next.
- `"sched_check_front"`: `O16` found front work. `O15` is next.
- `"sched_wait_front"`: `O16` found `V1` empty, or `O15` consumed the last
  front item. `O21` is next.
- `"sched_wait_front_signal"`: `O21` found `V5` empty. `O22` is next.
- `"sched_exit"`: `O21` found ready work. `O18` is next.
- `"sched_signal_ready"`: `O18` released the role. `O19` is next.
- `"worker_execute"`: `O41`, `O19`, or `O42` put the worker in the execution
  loop. `O43` is next.
- `"worker_execute_one"`: `O43` took the head of `V5` into `"task_id"`. `O42`
  is next.
- `"worker_wait"`: `O43` found `V5` empty. `O44` is next and returns the
  worker to `"idle"`.

`O16` keeps the state `"sched_check_waiting"` when it processes an expired
waiting task. `O15` keeps the state `"sched_check_front"` when more front
items remain.

## Shared-memory interaction

Task records and thread records have the fields given in the State section.
Helper operators `O23` through `O27` update one record field. Helper
operators `O1` through `O12` read or update sequence or function entries.
`O29`, `O45`, and `O39` construct initial records. `O14` provides symmetry
permutations.

Task status is atomically changed among pending, waiting, ready, and signaled.
A signal dominates a wakeup and combines wakeup with durable notification.
Pushing onto an empty front queue leads to a separate front-signal step.
Only the scheduler role consumes front and waiting work and produces ready
work.

## Transitions

The `A6` family appends a prepared task and, when needed,
signals the front queue. The `A5` family takes a task from
`V6`, chooses immediate or delayed posting, and starts that push.
`A8` atomically makes a task ready and requeues it when it was waiting.
`A7` atomically marks a task signaled, increments `V8`, and requeues a
waiting task. Each of `A5`, `A8`, and `A7` requires an `"idle"` user thread.
Each applies only to a task whose execution count is below `ExecTarget`. `A8`
also excludes a task whose status is `"signaled"` or `"ready"`. `A7` excludes
a task whose status is `"signaled"`. `A4(uid)` combines all user actions.

`O17` acquires the unique scheduler role. `O16`
nondeterministically processes an expired waiting task or moves toward front
processing or waiting. To process an expired waiting task, `O16` removes any
one task from `V10`. It appends that task to `V5` and sets its status to
`"ready"` only when its status is `"waiting"`. Otherwise the task only leaves
`V10`. The waiting branch is available whether or not `V1` is empty.

`O15` consumes the head item of `V1`. When the task's wait choice is true and
its status is `"pending"`, `O15` sets its status to `"waiting"` and adds it to
`V10`. Otherwise `O15` appends the task to `V5` and removes it from `V10`. In
that case, `O15` sets the status to `"ready"` only if the status was
`"pending"`. When `O15` consumes the last item of `V1`, it also sets `V2` to
false. `O21` decides whether to sleep or exit based on ready work. `O22` is
enabled when `V2` is true or `V10` is nonempty. `O22` sets `V2` to false and
retries. `O18` releases the role before `O19` notifies workers.
`A3(wid)` combines these phases.

`O41` joins execution while another worker schedules.
`O43` takes the ready-queue head or waits.
`O44` is enabled only when `V3` is true. It sets `V3` to false and retries
role election. `O42` executes its local task. It decrements `V8` only when
the task status is `"signaled"`. It increments the execution count, sets
the status to `"pending"` and `"do_wait"` to `NULL`, returns the task to
`V6`, clears its local task identifier, and continues as a worker. `A9(wid)` combines these phases.
`A1`, `A2`, and `Next` select a participant action.

## Faults

There are no crashes, task deletion, queue bounds, lost atomic signals, or
weak-memory effects. Deadlines are abstract nondeterministic expirations, and
notification flags permit the documented spurious wakeup behavior.

## Fairness

`Spec` permits stuttering and strongly requires both aggregate user progress
and aggregate worker-or-scheduler progress.

## Properties

`O28` requires a task to occur in at most one of the free
pool, front queue, ready queue, or a worker's local slot; transient overlap
with `V10` is intentionally excluded. `O32` contains that
condition. `O31` requires eventual permanent quiescence: every
task has executed `ExecTarget` times and returned to the pool, all queues and
signal counts are empty, notification flags are clear, and one worker remains
parked in the scheduler role.

## Observable Interface

Expose exactly:

- Constants: `ExecTarget`, `NULL`, `TaskIDs`, `WorkerThreadIDs`,
  `UserThreadIDs`
- Variables: `V6`, `V7`, `V11`, `V3`,
  `V5`, `V9`, `V8`, `V2`,
  `V1`, `V4`, `V10`
- User actions: `O36(uid, tid)`,
  `O38(uid)`, `O37(uid)`,
  `A6(uid)`, `O33(uid, tid, DoWait)`,
  `O34(uid, tid)`, `O35(uid, tid)`,
  `A5(uid)`, `A8(uid)`, `A7(uid)`,
  `A4(uid)`
- Scheduler actions: `O17(wid)`, `O16(wid)`,
  `O15(wid)`, `O21(wid)`,
  `O22(wid)`, `O18(wid)`,
  `O19(wid)`, `A3(wid)`
- Worker actions: `O41(wid)`, `O43(wid)`,
  `O44(wid)`, `O42(wid)`, `A9(wid)`
- Operators: `O14`, `O30`, `O46`, `O40`, `O13`,
  `O20`, `O27(v, b)`, `O24(v, b)`, `O25(v, b)`,
  `O26(v, b)`, `O23(v, b)`, `O4(s)`, `O3(s)`,
  `O2(s)`, `O5(s)`, `O6(i, v, s)`,
  `O8(v, s)`, `O1(v, s)`, `O12(i, v, s)`,
  `O9(i, v, s)`, `O10(i, v, s)`,
  `O11(i, v, s)`, `O7(i, v, s)`, `O29`,
  `O45`, `O39`, `Init`, `A2`, `A1`,
  `Next`, `O31`, `O28`, `O32`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
