# Bounded abortable queue lock

## Model

There are at least three threads and one shared lock. Every thread owns one
queue node and makes at most `MaxAttempt` attempts. `None` is distinct from all
threads. A finite patience bound `MaxDelay` is positive. Each attempt either
enters the critical section once or times out once.

The exact phase values are `outside`, `queued`, `timeoutRepair`, `detached`,
`granted`, `critical`, `releasing`, and `done`. The exact outcome values are
`none`, `acquired`, and `timeout`.

## State

Use these exact public aliases and TLA+ set expressions:

- `Phase == {"outside", "queued", "timeoutRepair", "detached", "granted",
  "critical", "releasing", "done"}`;
- `Outcome == {"none", "acquired", "timeout"}`;
- `MaybeProc == Proc \cup {None}`;
- `AttemptCount == 0..MaxAttempt`;
- `Delay == 0..MaxDelay`;
- `ProcSeq == Seq(Proc)`; and
- `LinkMap == [Proc -> MaybeProc]`.

The required observable variables have these exact types:

- `phase \in [Proc -> Phase]`;
- `queue \in ProcSeq`;
- `tail`, `owner`, and `repairing` are in `MaybeProc`;
- `pred`, `succ \in LinkMap`;
- `prevFixed`, `nextFixed`, and `grant` are in `[Proc -> BOOLEAN]`;
- `budget \in [Proc -> Delay]`;
- `outcome \in [Proc -> Outcome]`;
- `attempts`, `acquisitions`, and `timeouts` are in
  `[Proc -> AttemptCount]`; and
- `entered`, `cancelled \in ProcSeq`.

Duplicate-freedom is a safety invariant over `queue`, not part of the
representation type `ProcSeq`.
The outcome string `"none"` is distinct from the supplied model value `None`
used by `MaybeProc`.

`queue` is a duplicate-free sequence containing the current owner, if any,
followed by live waiters in FIFO enqueue order. `tail` is the last queued
thread, or `None` for an empty queue. `pred` and `succ` are the explicit
predecessor and successor links.

`phase`, `budget`, `grant`, and `outcome` hold per-thread control state.
`owner` is the unique lock owner or `None`. `repairing` names the one thread
whose timeout unlink is in progress, or `None`; `prevFixed` and `nextFixed`
record its two independently completed neighbor repairs. `attempts`,
`acquisitions`, and `timeouts` are per-thread counters. `entered` and
`cancelled` record completed acquisition and timeout outcomes in order.

Initially the queue is empty, links are `None`, all threads are outside with no
outcome, all counters and budgets are zero, all grants and repair flags are
false, and both logs are empty.

## Communication

Threads communicate only through the shared queue, links, grant flags, owner,
and repair marker. A grant is a local-spin notification from the predecessor:
there is never more than one granted non-owner.

## Transitions

- `BeginTry(p)` starts a bounded attempt by an outside thread whose attempt
  limit is not exhausted. It appends `p`, atomically installs the old tail as
  `pred[p]`, links the old tail to `p` when present, makes `p` the tail, loads
  `MaxDelay`, clears its old outcome and flags, and enters `queued`. It is
  disabled while a timeout repair is active.
- `WaitTick(p)` applies only to a queued thread that is not currently eligible
  to acquire. It decreases a positive budget by exactly one.
- `GrantHead(p)` applies only when no repair is active, the lock has no owner,
  `p` is the first queue element, and `p` is queued. It publishes `grant[p]`
  and enters `granted`.
- `EnterCritical(p)` consumes `grant[p]`, installs `p` as owner, increments its
  acquisition count, appends `p` to `entered`, records outcome `acquired`, and
  enters `critical`.
- `RequestTimeout(p)` applies only to a non-eligible queued thread with zero
  budget when no other repair is active. It makes `p` the repairer and enters
  `timeoutRepair`. A missing predecessor or successor counts as that side
  already repaired.
- `RepairPredecessor(p)` is one separate repair step. It redirects the current
  predecessor's successor link around `p` and marks the predecessor side
  fixed.
- `RepairSuccessor(p)` is another separate repair step. It redirects the
  current successor's predecessor link around `p` and marks the successor side
  fixed.
- `DetachTimedOut(p)` requires both sides fixed. It removes `p` from `queue`,
  repairs `tail` when `p` was last, clears `p`'s links and repair marker,
  increments its timeout count, appends it to `cancelled`, records outcome
  `timeout`, and enters `detached`.
- `FinishTimeout(p)` returns a detached thread to `outside` without changing
  its outcome or counters.
- `BeginRelease(p)` moves the current owner from `critical` to `releasing` when
  no timeout repair is active.
- `PassOrFree(p)` removes the releasing owner, clears its links and ownership,
  and enters `done`. If a surviving successor exists, it becomes the first
  queue element, its predecessor becomes `None`, it receives the unique grant,
  and enters `granted`. Otherwise the queue becomes empty and `tail` becomes
  `None`.
- `FinishRelease(p)` returns a done former owner to `outside`.

No other transition is allowed. In particular, an eligible free-lock head
cannot request timeout, a timed-out node cannot be granted, and queue-changing
enqueue, grant, or release operations do not interleave with the split neighbor
repair.

## Faults

There are no crashes or spurious wakeups. Timeout is a permitted operation
outcome, not a fault. Arbitrary thread pauses are modeled by interleaving and
stuttering.

## Fairness

Weak fairness is required for every step of an already-started attempt,
including wait ticks, grant/entry, both timeout repairs, detach/finish, and
release/handoff. Starting a new attempt is not fair. Without fairness a thread
may pause forever. Omitting predecessor-repair fairness can strand a cancelling
interior waiter; omitting entry fairness can strand a granted FIFO head.

## Properties

`TypeOK` states exact finite types. `Safety` requires well-formed queue
membership and links, a unique owner at the queue head, at most one grant,
outcome/counter consistency, and no acquisition by a cancelled attempt.
`Liveness` requires every begun bounded attempt eventually to contribute
exactly one acquisition or timeout outcome, and requires every acquired,
releasing, done, or detached attempt eventually to return its thread to
`outside`.

The evaluator executes candidate-authored `Safety` and `Liveness` directly as
diagnostic properties. Independent hidden safety and liveness properties
remain authoritative.

## Observable Interface

Expose exactly these observable variables, with auxiliary state permitted:

`phase`, `queue`, `tail`, `pred`, `succ`, `owner`, `repairing`, `prevFixed`,
`nextFixed`, `budget`, `grant`, `outcome`, `attempts`, `acquisitions`,
`timeouts`, `entered`, and `cancelled`.

Expose these parameterized actions with the stated signatures:

`BeginTry(p)`, `WaitTick(p)`, `GrantHead(p)`, `EnterCritical(p)`,
`RequestTimeout(p)`, `RepairPredecessor(p)`, `RepairSuccessor(p)`,
`DetachTimedOut(p)`, `FinishTimeout(p)`, `BeginRelease(p)`,
`PassOrFree(p)`, and `FinishRelease(p)`.

Expose `Init`, `Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`, and
`StateConstraint`.

## Deliverables

Submit `Solution.tla`, `Solution.cfg`, optional local helper modules, and
`submission.json`. Direct TLA+ and PlusCal are accepted, but PlusCal is scored
after translation and must expose the same observable API.
