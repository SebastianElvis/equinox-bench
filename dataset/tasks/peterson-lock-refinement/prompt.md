# Natural-language formalization task

## Model

Model Peterson mutual exclusion for exactly processes 1 and 2, together with a
refinement to a supplied abstract lock. `Other(p)` swaps the two identities.

## State

`c` maps each process to its intent flag, `turn` is one of the two processes,
and `pc` maps processes to controls `"a0"`, `"a1"`, `"a2"`, `"a3"`, `"cs"`,
or `"a4"`. Initially both flags are false, turn is 1, and both processes are
at `a0`.

## Shared-memory interaction

Each process repeatedly performs a noncritical step, raises its intent flag,
gives priority to the other process, waits until the other has no intent or
turn favors itself, enters and leaves the critical section, and lowers its
flag. Each labeled step is atomic.

## Transitions

- `a0(self)` advances from noncritical work to intent publication.
- `a1(self)` raises `c[self]`.
- `a2(self)` assigns `turn` to `Other(self)`.
- `a3(self)` enters `cs` only if the other flag is false or turn equals self.
- `cs(self)` performs the critical-section step and advances to exit.
- `a4(self)` lowers the process flag and returns to `a0`.
- `proc(self)` combines those six actions; `Next` chooses one process.

`Spec` consists of `Init`, the stuttering closure of `Next`, and no fairness.

## Faults

There are no crashes, weak-memory reorderings, process creation, or failures.

## Fairness

No fairness condition is imposed.

## Properties

`TypeOK` checks all domains. `Inv` relates flags to controls, constrains turn
while a process is in or leaving the critical section, and enforces mutual
exclusion. `pc_translation` and `lock_translation` map the implementation to
the abstract lock, whose behavior is exposed as `LSpec`.

## Observable Interface

Expose exactly:

- Variables: `pc`, `c`, `turn`
- Actions: `a0(self)`, `a1(self)`, `a2(self)`, `a3(self)`, `cs(self)`,
  `a4(self)`, `proc(self)`
- Operators: `Other(p)`, `ProcSet`, `Init`, `Next`, `Spec`, `TypeOK`,
  `lockcs(i)`, `Inv`, `pc_translation(label)`, `lock_translation`, `LSpec`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. The
provided abstract-lock module may be used locally.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[Peterson refinement model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/locks_auxiliary_vars/Peterson.tla),
[abstract lock](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/locks_auxiliary_vars/Lock.tla),
and [artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/locks_auxiliary_vars/README.md).
