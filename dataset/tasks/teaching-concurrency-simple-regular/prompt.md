# Natural-language formalization task

## Model

Model `N` cyclic processes. Process `i` is the sole writer of shared regular
register `x[i]` and reads the preceding register in the cycle. Each process
also owns atomic local register `y[i]`.

## State

A regular register is represented by a nonempty subset of zero and one. A
singleton is a stable value; the two-value set represents an in-progress
write that overlaps a possible read. `x` stores these register sets, `y`
stores local read results, and `pc` is each process's control state, ranging
exactly over the strings `"a1"`, `"a2"`, `"b"`, and `"Done"`.

Initially every `x[i]` contains only zero, every `y[i]` is zero, and every
process starts at control state `"a1"`, before its write.

## Communication

There are no messages. Processes communicate through single-writer regular
registers. A read overlapping a write may return either the old or new value;
a nonoverlapping read returns the stable singleton value.

## Transitions

- `a1(self)` begins writing one by changing `x[self]` from its initial stable
  value to the set containing both old and new values.
- `a2(self)` completes that write by leaving only one in `x[self]`.
- `b(self)` reads an arbitrary value currently represented by the preceding
  cyclic register into `y[self]`, then terminates that process.
- `proc(self)` combines those three steps. `Terminating` permits an unchanged
  step after every process is done, and `Next` combines process steps with
  this terminal behavior.

## Faults

There are no failures. The only weakened semantics is a regular-register read
overlapping the two-step write; registers are neither safe-only nor atomic.

## Fairness

`Spec` permits stuttering and imposes no fairness. `Termination` is therefore
reported as a property rather than assumed by scheduling.

## Properties

`TypeOK` types register sets, local values, and controls. `PCorrect` says that
if all processes finish, at least one local read returned one. `Inv` combines
typing, completed-write facts, and the condition ensuring `PCorrect`.
`Termination` requires eventual completion of every process.

## Observable Interface

- Constant and process set: `N, ProcSet`
- Variables: `x, y, pc`
- Required actions: `a1(self), a2(self), b(self), proc(self), Terminating`
- Required operators: `Init, Next, Spec, Termination, PCorrect, TypeOK, Inv`

Names and parameter order are exact. Auxiliary helper operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
Grounded in the pinned TLA+ Examples
[regular-register algorithm and proof](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/TeachingConcurrency/SimpleRegular.tla),
[artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/TeachingConcurrency/README.txt),
and Leslie Lamport's [On Interprocess Communication](https://lamport.azurewebsites.net/pubs/interprocess.pdf).
