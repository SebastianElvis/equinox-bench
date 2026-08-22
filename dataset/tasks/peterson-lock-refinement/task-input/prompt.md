# Natural-language formalization task

## Model

Model Peterson mutual exclusion for exactly processes 1 and 2, together with a
refinement to a supplied abstract lock. `O3(p)` swaps the two identities.

## State

`V1` maps each process to its intent flag, `V3` is one of the two processes,
and `V2` maps processes to controls `"a0"`, `"a1"`, `"a2"`, `"a3"`, `"cs"`,
or `"a4"`. Initially both flags are false, turn is 1, and both processes are
at `A1`.

## Shared-memory interaction

Each process repeatedly performs a noncritical step, raises its intent flag,
gives priority to the other process, waits until the other has no intent or
turn favors itself, enters and leaves the critical section, and lowers its
flag. Each labeled step is atomic.

## Transitions

- `A1(self)` advances from noncritical work to intent publication.
- `A2(self)` raises `V1[self]`.
- `A3(self)` assigns `V3` to `O3(self)`.
- `A4(self)` enters `A6` only if the other flag is false or turn equals self.
- `A6(self)` performs the critical-section step and advances to exit.
- `A5(self)` lowers the process flag and returns to `A1`.
- `A7(self)` combines those six actions; `Next` chooses one process.

`Spec` consists of `Init`, the stuttering closure of `Next`, and no fairness.

## Faults

There are no crashes, weak-memory reorderings, process creation, or failures.

## Fairness

No fairness condition is imposed.

## Properties

`O5` checks all domains. `O1` relates flags to controls, constrains turn
while a process is in or leaving the critical section, and enforces mutual
exclusion. `O8` and `O6` map the implementation to
the abstract lock, whose behavior is exposed as `O2`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: none
- Variables: `V1`, `V2`, `V3`
- Actions: `A1(self)`, `A2(self)`, `A3(self)`, `A4(self)`, `A5(self)`, `A6(self)`, `A7(self)`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3(p)`, `O4`, `O5`, `O6`, `O7(i)`, `O8(label)`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+. The
provided abstract-lock module may be used locally.
