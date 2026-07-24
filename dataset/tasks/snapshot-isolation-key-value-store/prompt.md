# Natural-language formalization task

## Model

Specify a finite key-value store with snapshot-isolated transactions. `Key`,
`Val`, and `TxId` are finite sets. A distinguished absence value is outside
`Val`. Transactions may overlap and may commit or roll back independently.

## State

`store` maps every key to a value or absence. `tx` is the set of open
transaction identifiers. Every transaction identifier has a private
`snapshotStore`, a set `written` of keys written locally, and a set `missed`
of keys changed by commits that occurred after its snapshot.

Initially the shared store and every private snapshot contain absence, no
transaction is open, and every write and missed-write set is empty.

## Communication

There is no message network. Transactions interact only by taking a copy of
the shared store when opened and by atomically merging their local writes at
commit.

## Transitions

- `OpenTx(t)` requires `t` to be closed, opens it, and copies the current
  shared store into its snapshot.
- `Add(t,k,v)` writes `v` locally only when the snapshot currently records
  absence at `k`.
- `Update(t,k,v)` writes `v` locally only when the snapshot currently records
  a different present value.
- `Remove(t,k)` writes absence locally only when the snapshot currently
  records a present value.
- Each local write records `k` in the transaction's `written` set.
- `RollbackTx(t)` closes the transaction without changing the shared store and
  clears all of its private state.
- `CloseTx(t)` succeeds only when `written[t]` and `missed[t]` are disjoint.
  It atomically copies exactly the locally written keys to the shared store,
  closes and clears `t`, and adds those keys to the missed-write set of every
  other transaction that remains open.
- `Next` chooses any enabled action and appropriate identifiers, keys, and
  values.

## Faults

No process, storage, or communication faults are modeled. A conflicting
write-write commit is disabled rather than retried or aborted automatically.

## Fairness

The source model imposes no fairness. The behavior permits stuttering and does
not guarantee that an open transaction eventually closes.

## Properties

`TypeInvariant` constrains every state component to its declared finite type.
`TxLifecycle` requires each open transaction to record every externally
changed, locally unwritten key as missed; every closed transaction must have a
blank snapshot and empty private sets. The specification maintains both
properties. It intentionally permits histories that are snapshot isolated but
not serializable.

## Observable Interface

- Constants: `Key, Val, TxId`
- Variables: `store, tx, snapshotStore, written, missed`
- Required operators: `Init, Next, Spec, TypeInvariant, TxLifecycle`
- Required parameterized actions: `OpenTx(t), Add(t,k,v), Update(t,k,v),
  Remove(t,k), RollbackTx(t), CloseTx(t)`

Names and parameter order are exact. Auxiliary state and helper operators are
allowed.

## Deliverables

Write an executable `Solution.tla` module, directly in TLA+ or as translatable
PlusCal, implementing this state machine and observable interface.

## Source record
This task is reconstructed from the pinned TLA+ Examples snapshot-isolation
key-value store and its README:

- https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/KeyValueStore/KeyValueStore.tla
- https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/KeyValueStore/README.md
