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

`V2[obj]` is a set of version records with fields `val` and "tr". `V9[t]` is
the set of transactions visible to transaction `t`. `V8[t]` is one of
`Unstarted`, `Open`, `Committed`, or `Aborted`. `V6[t]` is a natural logical
identifier or a distinguished absent-identifier value. `V3` records
transactions found in dependency cycles.

Initially every object has the version written by `T0` with value `V0`.
`T0` is committed with identifier zero. Other transactions are unstarted,
have no identifier, and see no transactions.

## Shared-memory interaction

Transactions interleave atomic actions over the shared version sets,
transaction states, visibility snapshots, and dependency relation. There are
no messages.

## Transitions

A start action takes a transaction. It starts an unstarted transaction,
assigns one more than the current maximum identifier, and takes a snapshot
that contains all currently committed transactions plus itself.

A read-start action takes a transaction and an object. It starts a read when
the transaction is open and has no busy operation. A version-selection helper
takes an object and a visibility set. It chooses the visible version with the
largest transaction identifier. A read action returns that version's value. A
read-end action finishes the read only with that value.

A write-start action takes a transaction, an object, and a value. A write-end
action takes the same parameters. It completes the write only when there is no
active writer and no committed concurrent write conflict for the object. It
replaces any earlier version from the same transaction.

A write-abort action takes a transaction and an object. It aborts a busy write
if a committed concurrent write conflict exists or the transaction is marked
deadlocked. A transaction-abort action aborts an open transaction with no busy
operation. A commit action commits an open transaction with no busy operation.

## Deadlock and completion

The dependency relation contains a directed edge from a transaction with a
busy write to a different open transaction that already has an active write
to the same object. A deadlock-detection action finds dependency-cycle members
that were not recorded before and adds them to `V3`.

The completion predicate says that every transaction is committed or aborted.
The termination action stutters when that predicate holds. `Next` chooses any
transaction action, deadlock detection, or termination.

## Faults

There are no process crashes, storage failures, message failures, or recovery.
A transaction may abort because of a write conflict, a detected deadlock, or
the explicit abort action.

## Fairness

The source uses weak fairness for finishing reads and writes, aborting
conflicting writes, starting transactions, and detecting deadlocks. It uses
strong fairness for commit or abort.

## Properties

`O5` says that the system eventually completes every transaction. This is the
only property enabled in the exact source config. `O6(t, obj)` says that
transaction `t` wrote a version of `obj`. `O2` detects two committed,
concurrent writers of one object whose visible values differ. `O4` is the
negation of `O2`.

`O1` is a record. Its fields "Deps", "TCD", and "stuck" hold the dependency
relation, its transitive closure, and its cycle members. `O3` preserves the
source's unusual check.
Let `S` be the members of `Tr` that are themselves equal to `Open`,
`Committed`, or `Aborted`. For each transaction `t` at operation `"s"` and
each `tt` in `S` other than `t`, require `V6[t] > V6[tt]` or
`V4[tt] = "s"`. The exact source config comments out `O3` and `O4`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Aborted`, `Busy`, `Committed`, `Err`, `Obj`, `Ok`, `Open`, `T0`, `Tr`, `Unstarted`, `V0`, `Val`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `O5`, `O6(t, obj)`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
