# Independent fair worker cycle

## Model

There is a finite, nonempty set `Proc` of independent workers.

## State

Expose `phase`, a total function assigning each worker exactly one of the
following exact quoted TLA+ strings:

```tla
Phase == {"idle", "ready", "done"}
```

The exact public type is `phase \in [Proc -> Phase]`. Unquoted model values or
alternative spellings do not satisfy the observable contract.

## Communication

Workers do not communicate.

## Transitions

`Start(p)` changes worker `p` from idle to ready. `Finish(p)` changes it from
ready to done. `Reset(p)` changes it from done to idle. Each action changes no
other worker.

## Faults

There are no failures.

## Fairness

Every parameterized transition is weakly fair.

## Properties

`TypeOK` gives the exact state type. `Safety` is equivalent to `TypeOK`.
`Liveness` requires that each ready worker eventually becomes done.

## Observable Interface

Expose exactly `phase`, the three parameterized actions, and `Init`, `Next`,
`Spec`, `TypeOK`, `Safety`, and `Liveness`.

## Deliverables

Submit either direct TLA+ or PlusCal in the standard package.
