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

## Shared-memory interaction

Task records have `status`, `do_wait`, and `exec_count`; thread records have
`state` and `task_id`. The `Set` and `Arr` helper families update record fields
and sequence or function entries. `O29`, `O45`, and
`O39` construct initial records. `O14` provides symmetry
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
`A8` atomically makes an eligible nonsignaled task ready and
requeues it when it was waiting. `A7` atomically marks an
eligible task signaled, increments `V8`, and requeues a waiting
task. `A4(uid)` combines all user actions.

`O17` acquires the unique scheduler role. `O16`
nondeterministically processes an expired waiting task or moves toward front
processing or waiting. `O15` consumes one front item, placing a
normal delayed post in `V10` or an immediate, woken, or signaled task
in `V5`. `O21` decides whether to sleep or exit based on
ready work; `O22` consumes a wake condition and retries.
`O18` releases the role before `O19` notifies workers.
`A3(wid)` combines these phases.

`O41` joins execution while another worker schedules.
`O43` takes the ready-queue head or waits.
`O44` consumes a ready notification and retries role election.
`O42` executes its local task, consumes a pending task signal,
increments the execution count, resets the task, returns it to `V6`,
and continues as a worker. `A9(wid)` combines these phases.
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
