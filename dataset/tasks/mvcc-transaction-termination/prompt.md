# Natural-language formalization task

## Model

Model a multi-version key-value database with concurrent transactions,
snapshot visibility, write conflicts, deadlock detection, commit, and abort.
Each transaction receives an increasing logical identifier when it starts.

The exact finite wrapper uses objects `x` and `y`; transactions `T0`, `T1`,
and `T2`; and values `V0`, `V1`, and `V2`. `T0` is the initially committed
transaction and `V0` is the initial value.

## State

Expose `op`, `arg`, `rval`, `tr`, `db`, `vis`, `tstate`, `tid`, and
`deadlocked`.

`op[t]` is one of `-`, `s`, `r`, `w`, `c`, or `a`. `arg[t]` is empty, an
object, or an object-value pair. `rval[t]` is a value or the exact result atom
`Ok`, `Busy`, or `Err`. `tr` identifies the transaction of the most recent
visible operation.

`db[obj]` is a set of version records with fields `val` and `tr`. `vis[t]` is
the set of transactions visible to transaction `t`. `tstate[t]` is one of
`Unstarted`, `Open`, `Committed`, or `Aborted`. `tid[t]` is a natural logical
identifier or `None`. `deadlocked` records transactions found in dependency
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
recorded and adds them to `deadlocked`.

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

`Terminates` says the system eventually reaches `Done`. This is the only
property enabled in the exact upstream config. `TypeOk`,
`NoConcurrentWrites`, and `IdsIncreaseMonotonically` exist in the source
wrapper but are commented out in the upstream config.

## Observable interface

Expose these exact source names:

- Constants: `Tr`, `Obj`, `Val`, `T0`, `V0`, `Unstarted`, `Open`,
  `Committed`, `Aborted`, `Ok`, `Err`, `Busy`
- Variables: `op`, `arg`, `rval`, `tr`, `db`, `vis`, `tstate`, `tid`,
  `deadlocked`
- Actions: `StartTransaction(t)`, `BeginRd(t,obj)`, `EndRd(t,obj,val)`,
  `BeginWr(t,obj,val)`, `EndWr(t,obj,val)`, `AbortWr(t,obj)`, `Abort(t)`,
  `Commit(t)`, `DetectDeadlock`, `Termination`
- Operators: `None`, `SnapInit`, `TypeOk`, `CTs`, `Max`, `mxid`, `GetVer`,
  `Get`, `ActiveWrite`, `Deps`, `CommittedWrite`, `Concurrent`,
  `WriteConflict`, `Done`, `v`, `Init`, `Next`, `L`, `Spec`, `Terminates`,
  `Wrote(t,obj)`, `ConcurrentWrite`,
  `NoConcurrentWrites`, `IdsIncreaseMonotonically`

Do not rename or omit these names. You may add helper operators and auxiliary
variables.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. It must
support the exact upstream finite config and configured termination property.

## Source record
This prompt paraphrases the pinned
[MVCC model](https://github.com/lorin/snapshot-isolation-tla/blob/5a6cd3d3b72f063784f8847731e28f291208231e/MVCC.tla),
[model-checking wrapper](https://github.com/lorin/snapshot-isolation-tla/blob/5a6cd3d3b72f063784f8847731e28f291208231e/MCMVCC.tla),
[configuration](https://github.com/lorin/snapshot-isolation-tla/blob/5a6cd3d3b72f063784f8847731e28f291208231e/MCMVCC.cfg),
and [linked design articles](https://github.com/lorin/snapshot-isolation-tla/blob/5a6cd3d3b72f063784f8847731e28f291208231e/README.md).
