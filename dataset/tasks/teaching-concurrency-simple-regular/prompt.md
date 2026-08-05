# Natural-language formalization task

## Model

Model `N` cyclic processes. Process `i` is the sole writer of shared regular
register `V2[i]` and reads the preceding register in the cycle. Each process
also owns atomic local register `V3[i]`.

## State

A regular register is represented by a nonempty subset of zero and one. A
singleton is a stable value; the two-value set represents an in-progress
write that overlaps a possible read. `V2` stores these register sets, `V3`
stores local read results, and `V1` is each process's control state, ranging
exactly over the strings `"a1"`, `"a2"`, `"b"`, and `"Done"`.

Initially every `V2[i]` contains only zero, every `V3[i]` is zero, and every
process starts at control state `"a1"`, before its write.

## Communication

There are no messages. Processes communicate through single-writer regular
registers. A read overlapping a write may return either the old or new value;
a nonoverlapping read returns the stable singleton value.

## Transitions

- `A2(self)` begins writing one by changing `V2[self]` from its initial stable
  value to the set containing both old and new values.
- `A3(self)` completes that write by leaving only one in `V2[self]`.
- `A4(self)` reads an arbitrary value currently represented by the preceding
  cyclic register into `V3[self]`, then terminates that process.
- `A5(self)` combines those three steps. `A1` permits an unchanged
  step after every process is done, and `Next` combines process steps with
  this terminal behavior.

## Faults

There are no failures. The only weakened behavior is a regular-register read
overlapping the two-step write; registers are neither safe-only nor atomic.

## Fairness

`Spec` permits stuttering and imposes no fairness. `O4` is therefore
reported as a property rather than assumed by scheduling.

## Properties

`O5` types register sets, local values, and controls. `O2` says that
if all processes finish, at least one local read returned one. `O1` combines
typing, completed-write facts, and the condition ensuring `O2`.
`O4` requires eventual completion of every process.

## Observable Interface

- Constant and process set: `N, O3`
- Variables: `V2, V3, V1`
- Required actions: `A2(self), A3(self), A4(self), A5(self), A1`
- Required operators: `Init, Next, Spec, O4, O2, O5, O1`

Names and parameter order are exact. Auxiliary helper operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+.
