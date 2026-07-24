# Natural-language formalization task

## Model

Model two-phase commit over resource managers `RM`, one transaction manager,
and one backup transaction manager. `RMMAYFAIL` controls whether a resource
manager may fail, and `TMMAYFAIL` whether the transaction manager may fail
after choosing an outcome.

## State

Each resource manager is working, prepared, committed, aborted, or failed.
The transaction manager state is init, commit, abort, or hidden. Program
counters distinguish every manager's phase. Initially all resource managers
work, the transaction manager is initial, and the backup waits.

## Communication

Messages are abstracted into the shared manager states. A hidden transaction
manager outcome represents failure after deciding but before that outcome is
fully visible. The backup can infer an outcome only from participant states.

## Transitions

- A working resource manager may prepare. It commits after visible commit, or
  aborts while still working or after visible abort. If enabled, one resource
  manager may fail.
- The transaction manager chooses commit when every resource manager is
  prepared or one already committed. It chooses abort when some manager
  aborted/failed and none committed.
- After selecting commit or abort, the transaction manager publishes that
  state and may replace it by hidden if failure is enabled.
- When the outcome is hidden, the backup selects commit under the same commit
  condition or abort under the same abort condition.
- A manager terminates once it can no longer progress; the fully terminated
  system may stutter.

## Faults

Resource-manager failure is bounded to at most one failed manager. The
transaction manager may hide a chosen decision. The backup does not fail.

## Fairness

Weakly fairly schedule every resource manager, transaction manager, and backup
manager. `Termination` requires every program counter eventually to be Done.

## Properties

`TypeOK` constrains all states. `Consistency` forbids one resource manager
committing while another aborts. `NotCommitted` is exposed as the source's
diagnostic property.

## Observable Interface

- Constants: `RM, RMMAYFAIL, TMMAYFAIL`
- Variables: `rmState, tmState, pc`
- Required operators: `Init, Next, Spec, Termination, TypeOK, Consistency,
  NotCommitted`
- Required actions: `RManager(self), TManager, BTManager, Terminating`

Names and parameter order are exact.

## Deliverables

Write an executable `Solution.tla` module implementing this protocol.

## Source record
- https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/transaction_commit/2PCwithBTM.tla
- https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/transaction_commit/README
