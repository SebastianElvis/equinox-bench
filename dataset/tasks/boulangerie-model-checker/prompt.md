# Natural-language formalization task

## Model

Model the Moses-Patkin Boulangerie mutual-exclusion algorithm for `N`
processes, sequentializing its examination of peers. Safe registers permit
arbitrary intermediate values during a write. `MaxNat` supplies the finite
checker domain and bounds each ticket.

## State

`num`, `flag`, `pc`, `unchecked`, `max`, and `nxt` have the bakery meanings.
`previous` additionally remembers the last ticket observed while waiting on a
peer, or -1 before the first observation. Initially tickets and flags are
zero/false, previous values are -1, and processes are noncritical.

## Shared-memory interaction

Entry chooses `max + 1`. A process with ticket 1 checks only smaller process
ids; otherwise it checks every peer. While waiting, a peer may be dismissed if
its ticket is zero, self has lexicographic priority, or two successive reads
observe a change. This last rule captures the Boulangerie safe-register
argument.

## Transitions

`ncs`, `e1`, and `e2` begin entry, settle the choosing flag, and scan for the
maximum. `e3` allows arbitrary ticket writes before settling on `max + 1`.
`e4` settles the choosing flag false and initializes the peer set according to
whether self's ticket is 1. `w1` selects a peer, waits for its flag to clear,
and resets `previous`. `w2` either dismisses the peer under one of the three
conditions or saves its current ticket and rereads. Empty work enters `cs`.
`cs` advances to exit; `exit` allows arbitrary ticket writes before settling
zero. `p(self)` combines all actions.

## Faults

There are no crashes or weak-memory effects. Arbitrary intermediate safe-
register values are the only nondeterminism beyond scheduling.

## Fairness

For each process, require weak fairness of its combined action whenever it is
outside the noncritical control.

## Properties

`TypeOK`, `MutualExclusion`, `Inv`, `DeadlockFree`, and `StarvationFree` have
their standard typing, safety, inductive, and progress meanings.
`StateConstraint` bounds tickets for checking.

## Observable Interface

Expose exactly:

- Constants: `N`, `MaxNat`
- Variables: `num`, `flag`, `pc`, `unchecked`, `max`, `nxt`, `previous`
- Actions: `ncs(self)`, `e1(self)`, `e2(self)`, `e3(self)`, `e4(self)`,
  `w1(self)`, `w2(self)`, `cs(self)`, `exit(self)`, `p(self)`
- Operators: `Procs`, `ProcSet`, `Init`, `Next`, `Spec`, `TypeOK`,
  `MutualExclusion`, `Before(i, j)`, `IInv`, `Inv`, `Trying(i)`,
  `DeadlockFree`, `StarvationFree`, `NatOverride`, `StateConstraint`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[Boulangerie algorithm](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Bakery-Boulangerie/Boulanger.tla),
[checker wrapper](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Bakery-Boulangerie/MCBoulanger.tla),
and [artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Bakery-Boulangerie/README.md).
