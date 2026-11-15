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

`V6` is the set of tasks available for another post. `V7` maps every task
in `TaskIDs` to its status, wait choice, and execution count. `V9` maps every
user thread in `UserThreadIDs` to its control phase and current task. `V11`
maps every worker thread in `WorkerThreadIDs` to its control phase and current
task.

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
`NULL` when the thread has no current task. Every thread starts as
`[state |-> "idle", task_id |-> NULL]`. Every return of a thread to `"idle"`
sets its `"task_id"` field to `NULL`. The `"state"` field of a user thread in
`V9` holds one of three string values:

- `"idle"`: the user thread has no operation in progress.
- `"push_front"`: the user thread changed the status of a waiting task and
  must still push that task to `V1` (`A6(uid)`).
- `"push_front_signal"`: the user thread pushed a task to an empty `V1` and
  must still raise the front signal (`A6(uid)`).

The `"state"` field of a worker thread in `V11` holds one of ten string
values. The worker holds the scheduler role in every value from
`"sched_check_waiting"` to `"sched_exit"`:

- `"idle"`: the worker has no role. When `V4` is `FALSE`, the worker can
  take the scheduler role. Then `V4` becomes `TRUE` and the worker goes to
  `"sched_check_waiting"`. When `V4` is `TRUE`, the worker can enter worker
  mode. Then the worker goes to `"worker_execute"`.
- `"sched_check_waiting"`: in each step the worker does one of three things.
  When `V1` is nonempty, it can go to `"sched_check_front"`. When `V1` is
  empty, it can go to `"sched_wait_front"`. When `V10` is nonempty, it can
  remove any one task from `V10` and stay in `"sched_check_waiting"`. The
  removed task becomes `"ready"` and goes to the end of `V5` only when its
  status is `"waiting"`. Otherwise, `V7` and `V5` do not change.
- `"sched_check_front"`: in each step the worker pops exactly one task from
  the head of `V1`. When that task was the last task in `V1`, the worker goes
  to `"sched_wait_front"`. Otherwise, the worker stays in
  `"sched_check_front"`. When the wait choice of the task is `TRUE` and its
  status is `"pending"`, the task becomes `"waiting"` and joins `V10`.
  Otherwise, the task leaves `V10` and goes to the end of `V5`. In this case
  the status changes to `"ready"` only when it was `"pending"`.
- `"sched_wait_front"`: the worker checks whether `V5` is empty. If `V5` is
  empty, the worker goes to `"sched_wait_front_signal"`. Otherwise, it goes
  to `"sched_exit"`.
- `"sched_wait_front_signal"`: the worker waits until `V2` is `TRUE` or `V10`
  is nonempty. Then it sets `V2` to `FALSE` and goes to `"sched_exit"`.
- `"sched_exit"`: the worker releases the scheduler role. `V4` becomes
  `FALSE`, and the worker goes to `"sched_signal_ready"`.
- `"sched_signal_ready"`: the worker sets `V3` to `TRUE` and goes to
  `"worker_execute"`.
- `"worker_execute"`: the worker polls `V5`. When `V5` is empty, the worker
  goes to `"worker_wait"`. Otherwise, the worker pops the head of `V5`, puts
  that task in its `"task_id"` field, and goes to `"worker_execute_one"`.
- `"worker_wait"`: `V5` was empty. The worker waits until `V3` is `TRUE`.
  Then it sets `V3` to `FALSE` and returns to `"idle"`.
- `"worker_execute_one"`: the worker executes the task in its `"task_id"`
  field. The task gets status `"pending"`, its execution count increases by
  one, its wait choice becomes `NULL`, and the task returns to `V6`. When the
  task had status `"signaled"`, `V8` decreases by one. Otherwise, `V8` does
  not change. The worker then goes to `"worker_execute"` with `"task_id"`
  set to `NULL`.

`V1` is the multi-producer, single-consumer queue from users to the
scheduler role. `V5` is the single-producer, multi-consumer queue from
the scheduler role to workers. Both queues are sequences of task identifiers.
A push appends to the end, and a pop removes the head. `V10` is the
scheduler-owned set of tasks waiting for nondeterministic deadline expiry.

`V2` is the front signal, and `V3` is the ready signal. Each signal is a
Boolean. A raise sets the signal to `TRUE`, also when it is already `TRUE`.
A consume sets the signal to `FALSE`.
`V4` is a Boolean that records ownership of the scheduler role. It is `TRUE`
while a worker holds the role.
`V8` is an integer. It counts task signals that users have sent but workers
have not yet consumed.

Initially `V6` equals `TaskIDs`, and every task in `V7` is
`[status |-> "pending", do_wait |-> FALSE, exec_count |-> 0]`. All threads
are idle with `"task_id"` `NULL`. `V1` and `V5` are `<< >>`, and `V10` is
`{}`. `V2`, `V3`, and `V4` are `FALSE`. `V8` is 0.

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

- `A5(uid)` posts a free task either immediately or with a wait. It needs an
  idle user and a task in `V6` whose execution count is less than
  `ExecTarget`. It removes the task from `V6` and sets the wait choice of the
  task to `FALSE` or `TRUE`. It does not change the task status. In the same
  step it pushes the task to the end of `V1`. When `V1` was empty, the user
  goes to `"push_front_signal"` and its `"task_id"` stays `NULL`. Otherwise,
  the user stays idle.
- `A6(uid)` completes a split user phase. From `"push_front"`, the user
  pushes the task in its `"task_id"` field to the end of `V1`. When `V1` was
  empty, the user goes to `"push_front_signal"` and keeps its `"task_id"`.
  Otherwise, the user returns to `"idle"`. From `"push_front_signal"`, the
  user sets `V2` to `TRUE` and returns to `"idle"`.
- `A8(uid)` requests early execution of an existing task. It needs an idle
  user. It selects any task in `TaskIDs`, also a task in `V6`, whose
  execution count is less than `ExecTarget` and whose status is neither
  `"ready"` nor `"signaled"`. The task status becomes `"ready"`. When the old
  status was `"waiting"`, the user goes to `"push_front"` with the task in
  its `"task_id"` field. Otherwise, the user stays idle.
- `A7(uid)` atomically requests early execution and records a
  signal for the task. It needs an idle user. It selects any task in
  `TaskIDs`, also a task in `V6`, whose execution count is less than
  `ExecTarget` and whose status is not `"signaled"`. The task status becomes
  `"signaled"`, and `V8` increases by one. When the old status was
  `"waiting"`, the user goes to `"push_front"` with the task in its
  `"task_id"` field. Otherwise, the user thread does not change.
- `A4(uid)` is the disjunction of `A6(uid)`, `A5(uid)`, `A8(uid)`, and
  `A7(uid)`.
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
