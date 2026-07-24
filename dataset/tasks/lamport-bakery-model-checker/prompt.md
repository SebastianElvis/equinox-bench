# Natural-language formalization task

## Model

Model Lamport's atomic bakery algorithm for `N` processes using safe-register
semantics. Process identities are 1 through `N`. `MaxNat` bounds naturals only
in the checker wrapper and `StateConstraint` bounds every ticket below it.

## State

`num` is each process's ticket and `flag` says it is choosing. `pc` is the
control location. Per-process locals are `unchecked`, the set still to inspect;
`max`, the largest observed ticket; and `nxt`, the currently inspected process.
Initially tickets and flags are zero/false, locals are empty or zero, and all
processes are noncritical.

## Shared-memory interaction

A safe-register write is represented by any number of arbitrary type-correct
writes followed by the intended value. A process chooses a ticket greater than
the maximum it observed, then waits for every other process to finish choosing
and for its `(ticket, id)` pair to precede theirs lexicographically.

## Transitions

`ncs(self)` starts entry. `e1(self)` performs arbitrary flag writes before
settling true and initializing the scan. `e2(self)` inspects ticket values in
any order and computes a maximum. `e3(self)` performs arbitrary ticket writes
before settling on some value greater than that maximum. `e4(self)` performs
arbitrary flag writes before settling false and initializing the wait set.
`w1(self)` selects another process and waits for its choosing flag to clear.
`w2(self)` removes it after its ticket is zero or self has lexicographic
priority. `cs(self)` performs the critical step. `exit(self)` performs
arbitrary ticket writes before settling zero. `p(self)` combines these actions.

## Faults

There are no crashes or weak-memory effects. Nondeterministic intermediate
writes model safe, non-atomic registers.

## Fairness

For every process, require weak fairness of its combined action whenever it is
outside the noncritical control.

## Properties

`TypeOK` checks all domains. `MutualExclusion` forbids two distinct critical
controls. `Inv` combines typing with the upstream inductive invariant.
`DeadlockFree` and `StarvationFree` state progress from trying to critical
entry.

## Observable Interface

Expose exactly:

- Constants: `N`, `MaxNat`
- Variables: `num`, `flag`, `pc`, `unchecked`, `max`, `nxt`
- Actions: `ncs(self)`, `e1(self)`, `e2(self)`, `e3(self)`, `e4(self)`,
  `w1(self)`, `w2(self)`, `cs(self)`, `exit(self)`, `p(self)`
- Operators: `Procs`, `ProcSet`, `Init`, `Next`, `Spec`, `TypeOK`,
  `MutualExclusion`, `Before(i, j)`, `IInv`, `Inv`, `Trying(i)`,
  `DeadlockFree`, `StarvationFree`, `NatOverride`, `StateConstraint`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[Bakery algorithm](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Bakery-Boulangerie/Bakery.tla),
[checker wrapper](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Bakery-Boulangerie/MCBakery.tla),
and [artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Bakery-Boulangerie/README.md).
