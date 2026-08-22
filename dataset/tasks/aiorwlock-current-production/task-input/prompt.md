# Natural-language formalization task

## Model

Model an asynchronous reader-writer lock over a nonempty finite set `Task`.
Each task may acquire for reading, acquire for writing, downgrade a held write
lock by additionally acquiring for reading, and release either mode.

## State

`V1` is the number of active read holds. `V2` is the number of active
write holds and is bounded by two in the type invariant. `V3` maps each task
to `"Waiting"`, `"Read"`, `"Write"`, `"WriteRead"`, or `"Finished"`.

Initially every task is waiting and both counters are zero.

## Shared-memory interaction

Distinct read holders may coexist. A write acquisition requires both counters
to be zero. A task already holding the write lock may add a read hold, entering
the combined state; releases from the combined state retain the other mode.

## Transitions

- `A1(t)` lets a waiting task acquire read mode when no write is held,
  incrementing `V1`; alternatively, a task in Write adds a read hold and
  becomes WriteRead.
- `A2(t)` lets a waiting task acquire write mode only when fully
  unlocked, increments `V2`, and records Write.
- `A3(t)` decrements a positive reader count. A Read task finishes; a
  WriteRead task retains Write.
- `A4(t)` decrements a positive writer count. A Write task finishes; a
  WriteRead task retains Read.
- `A5` is a stuttering action enabled only when every task is Finished.

`Next` existentially chooses a task and one of those actions. `Spec` allows
stuttering.

The candidate `Init` must admit exactly the initial state described above.
The candidate `Next` must implement exactly the transition relation described
above.

## Faults

There are no cancellation, timeout, crash, reentrancy beyond write-to-read
downgrade, or dynamic-task effects.

## Fairness

No fairness condition is imposed.

## Properties

`O1` checks the task-state map and counter ranges. The safety condition
prohibits a Write or WriteRead task from coexisting with any Read, Write, or
WriteRead state held by a different task.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: none
- Variables: `V1`, `V2`, `V3`
- Actions: `A1(t)`, `A2(t)`, `A3(t)`, `A4(t)`, `A5`
- Operators: `Init`, `Next`, `Spec`, `O1`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
