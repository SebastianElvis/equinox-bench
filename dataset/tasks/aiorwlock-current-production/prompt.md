# Natural-language formalization task

## Model

Model an asynchronous reader-writer lock over a nonempty finite set `Task`.
Each task may acquire for reading, acquire for writing, downgrade a held write
lock by additionally acquiring for reading, and release either mode.

## State

`RState` is the number of active read holds. `WState` is the number of active
write holds and is bounded by two in the type invariant. `Lock` maps each task
to `"Waiting"`, `"Read"`, `"Write"`, `"WriteRead"`, or `"Finished"`.

Initially every task is waiting and both counters are zero.

## Shared-memory interaction

Distinct read holders may coexist. A write acquisition requires both counters
to be zero. A task already holding the write lock may add a read hold, entering
the combined state; releases from the combined state retain the other mode.

## Transitions

- `RAquire(t)` lets a waiting task acquire read mode when no write is held,
  incrementing `RState`; alternatively, a task in Write adds a read hold and
  becomes WriteRead.
- `WAquire(t)` lets a waiting task acquire write mode only when fully
  unlocked, increments `WState`, and records Write.
- `RRelease(t)` decrements a positive reader count. A Read task finishes; a
  WriteRead task retains Write.
- `WRelease(t)` decrements a positive writer count. A Write task finishes; a
  WriteRead task retains Read.
- `Finished` is a stuttering action enabled only when every task is Finished.

`Next` existentially chooses a task and one of those actions. `Spec` allows
stuttering.

The candidate `Init` must admit the same initial states as the source
`LockInit`; the candidate `Next` must implement the source `Next` transition
relation.

## Faults

There are no cancellation, timeout, crash, reentrancy beyond write-to-read
downgrade, or dynamic-task effects.

## Fairness

No fairness condition is imposed.

## Properties

`TypeOK` checks the task-state map and counter ranges. `LockInv` prohibits a
Write or WriteRead task from coexisting with any Read, Write, or WriteRead
state held by a different task.

## Observable Interface

Expose exactly:

- Constant: `Task`
- Variables: `RState`, `WState`, `Lock`
- Actions: `RAquire(t)`, `WAquire(t)`, `RRelease(t)`, `WRelease(t)`,
  `Finished`
- Candidate semantic entry points: `Init`, `Next`
- Required source-compatible operators: `TypeOK`, `LockInit`, `Rlocked`, `Wlocked`,
  `Unlocked`, `WOwn(t)`, `Spec`, `LockInv`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.
Preserve the upstream spelling `RAquire` and `WAquire`.

## Source record
This prompt paraphrases the pinned aiorwlock
[reader-writer lock model](https://github.com/aio-libs/aiorwlock/blob/62c1978c406fba5517b26f1b12d346b7579104c4/spec/aiorwlock.tla)
and [project documentation](https://github.com/aio-libs/aiorwlock/blob/62c1978c406fba5517b26f1b12d346b7579104c4/README.rst).
