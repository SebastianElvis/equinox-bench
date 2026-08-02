# Natural-language formalization task

## Model

Model a multi-version key-value database with concurrent transactions,
snapshot visibility, write conflicts, deadlock detection, commit, and abort.
Each transaction receives an increasing logical identifier when it starts.

The exact finite wrapper uses objects `x` and `y`; transactions `T0`, `T1`,
and `T2`; and values `V0`, `V1`, and `V2`. `T0` is the initially committed
transaction and `V0` is the initial value.

## State

Expose `V4`, `V1`, `V5`, `V7`, `V2`, `V9`, `V8`, `V6`, and
`V3`.

`V4[t]` is one of `-`, `s`, `r`, `w`, `c`, or `a`. `V1[t]` is empty, an
object, or an object-value pair. `V5[t]` is a value or the exact result atom
`Ok`, `Busy`, or `Err`. `V7` identifies the transaction of the most recent
visible operation.

`V2[obj]` is a set of version records with fields `val` and `V7`. `V9[t]` is
the set of transactions visible to transaction `t`. `V8[t]` is one of
`Unstarted`, `Open`, `Committed`, or `Aborted`. `V6[t]` is a natural logical
identifier or `None`. `V3` records transactions found in dependency
cycles.

Initially every object has the version written by `T0` with value `V0`.
`T0` is committed with identifier zero. Other transactions are unstarted,
have no identifier, and see no transactions.

## Shared-memory interaction

Transactions interleave atomic actions over the shared version sets,
transaction states, visibility snapshots, and dependency relation. There are
no messages.

## Transitions

`StartTransaction(t)` starts an unstarted transaction, assigns one more than
the current maximum identifier, and takes a snapshot containing all currently
committed transactions plus itself.

`BeginRd(t,obj)` starts a read when the transaction is open and has no busy
operation. `GetVer(obj,vist)` chooses the visible version with the largest
transaction identifier. `Get(t,obj)` returns its value. `EndRd(t,obj,val)`
finishes the read only with that value.

`BeginWr(t,obj,val)` starts a write. `EndWr(t,obj,val)` completes it only when
there is no active writer and no committed concurrent write conflict for the
object. It replaces any earlier version from the same transaction.

`AbortWr(t,obj)` aborts a busy write if a committed concurrent write conflict
exists or the transaction is marked deadlocked. `Abort(t)` aborts an open
transaction with no busy operation. `Commit(t)` commits an open transaction
with no busy operation.

## Deadlock and completion

`Deps` contains a directed edge from a transaction with a busy write to a
different open transaction that already has an active write to the same
object. `DetectDeadlock` finds dependency-cycle members not previously
recorded and adds them to `V3`.

`Done` says every transaction is committed or aborted. `Termination` stutters
when `Done` holds. `Next` chooses any transaction action, deadlock detection,
or termination.

## Faults

There are no process crashes, storage failures, message failures, or recovery.
A transaction may abort because of a write conflict, a detected deadlock, or
the explicit abort action.

## Fairness

The source uses weak fairness for finishing reads and writes, aborting
conflicting writes, starting transactions, and detecting deadlocks. It uses
strong fairness for commit or abort.

## Properties

`O5` says the system eventually reaches `Done`. This is the only
property enabled in the exact source config. `TypeOk`,
`O4`, and `IdsIncreaseMonotonically` exist in the source
wrapper but are commented out in the source config.

## Observable interface

Expose these exact source names:

- Constants: `Tr`, `Obj`, `Val`, `T0`, `V0`, `Unstarted`, `Open`,
  `Committed`, `Aborted`, `Ok`, `Err`, `Busy`
- Variables: `V4`, `V1`, `V5`, `V7`, `V2`, `V9`, `V8`, `V6`,
  `V3`
- Actions: `StartTransaction(t)`, `BeginRd(t,obj)`, `EndRd(t,obj,val)`,
  `BeginWr(t,obj,val)`, `EndWr(t,obj,val)`, `AbortWr(t,obj)`, `Abort(t)`,
  `Commit(t)`, `DetectDeadlock`, `Termination`
- Operators: `None`, `SnapInit`, `TypeOk`, `CTs`, `Max`, `mxid`, `GetVer`,
  `Get`, `ActiveWrite`, `Deps`, `CommittedWrite`, `Concurrent`,
  `WriteConflict`, `Done`, `v`, `Init`, `Next`, `L`, `Spec`, `O5`,
  `O6(t,obj)`, `O2`,
  `O4`, `IdsIncreaseMonotonically`

Do not rename or omit these names. You may add helper operators and auxiliary
variables.

## Deliverables

Write an executable module named `Solution` in direct TLA+. It must
support the exact source finite config and configured termination property.
