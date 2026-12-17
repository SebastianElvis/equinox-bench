# Natural-language formalization task

## Model

Model a multi-version key-value database with concurrent transactions,
snapshot visibility, write conflicts, deadlock detection, commit, and abort.
Each transaction receives an increasing logical identifier when it starts.

The exact finite wrapper uses objects `x` and `y`; transactions `T0`, `T1`,
and `T2`; and values `V0`, `V1`, and `V2`. These three value names are model values,
not the variables `V1` and `V2`. `T0` is the initially committed
transaction and `V0` is the initial value.

## State

Expose `V4`, `V1`, `V5`, `V7`, `V2`, `V9`, `V8`, `V6`, and
`V3`.

`V4[t]` is one of the strings `"-"`, `"s"`, `"r"`, `"w"`, `"c"`, or `"a"`.
`V1[t]` is the empty tuple `<<>>`, an object, or a two-element tuple
`<<obj, val>>` with the object first. `V5[t]` is a value or the exact result
constant `Ok`, `Busy`, or `Err`. `V7` is the transaction of the most recent
transaction action.

`V2[obj]` is a set of version records. Each version record has exactly two
fields: `val` holds the written value, and "tr" holds the writing
transaction. `V9[t]` is
the set of transactions visible to transaction `t`. `V8[t]` is one of the
constants `Unstarted`, `Open`, `Committed`, or `Aborted`. `V6[t]` is a
natural logical identifier or the absent identifier. The given configuration
assigns a model value to the name None. Declare or define that name, and use
that model value as the absent identifier. `V3` is the set of
transactions found in dependency cycles.

Initially every object has exactly one version. Its `val` field is `V0`,
and its "tr" field is `T0`.
`V8` maps `T0` to `Committed` and every other transaction to `Unstarted`.
`V6` maps `T0` to zero and every other transaction to the absent
identifier. `V4` maps every
transaction to `"-"`. `V1` maps every transaction to `<<>>`. `V5` maps every
transaction to `Ok`. `V7` is `T0`. `V3` is empty. `V9` maps every
transaction, `T0` included, to the empty set.

## Shared-memory interaction

Transactions interleave atomic actions over the shared version sets,
transaction states, visibility snapshots, and dependency relation. There are
no messages.

## Transitions

Every transaction action below sets `V7` to its transaction `t`. Each action
changes only the variables that its description names. No action other than
write-end changes `V2`.

A start action takes a transaction. It requires `V8[t] = Unstarted`. It sets
`V8[t]` to `Open` and sets `V6[t]` to one more than the greatest identifier
other than the absent identifier. It sets `V9[t]` to the set of all `Committed`
transactions plus `t`. It sets `V4[t]` to `"s"`, `V1[t]` to `<<>>`, and
`V5[t]` to `Ok`.

A transaction has a busy operation when its `V5` entry is `Busy`.

A read-start action takes a transaction and an object. It requires an open
transaction with no busy operation. It sets `V4[t]` to `"r"`, `V1[t]` to the
object, and `V5[t]` to `Busy`. A version-selection helper takes an object and
a visibility set. It chooses the version of the object whose transaction is
in the set and has the largest identifier. A read action returns the value of
the version that the helper selects for the object and `V9[t]`. A read-end
action takes a transaction, an object, and a value. It requires
`V4[t] = "r"`, `V5[t] = Busy`, and `V1[t]` equal to the object. The value
must equal the read result. It sets `V5[t]` to that value and leaves `V4[t]`
and `V1[t]` unchanged.

A write-start action takes a transaction, an object, and a value. It requires
an open transaction with no busy operation. It sets `V4[t]` to `"w"`, `V1[t]`
to `<<obj, val>>`, and `V5[t]` to `Busy`.

An active writer of an object is an `Open` transaction that already has a
version of that object in `V2`. Two transactions are concurrent when neither
is in the `V9` set of the other. A committed concurrent write conflict for
`t` and an object exists when another `Committed` transaction, concurrent
with `t`, has a version of that object in `V2`.

A write-end action takes the same parameters as write-start. It requires
`V4[t] = "w"`, `V5[t] = Busy`, and `V1[t] = <<obj, val>>`. It also requires
that no transaction other than `t` is an active writer of the object, and
that no committed concurrent write conflict exists for `t` and the object. It
removes every earlier version of the object from `t`. It adds a version whose
`val` field is the value and whose "tr" field is `t`. It sets `V5[t]` to `Ok` and leaves `V4[t]` and
`V1[t]` unchanged.

A write-abort action takes a transaction and an object. The object can be any
object, not only the object of the busy write. It requires `V4[t] = "w"` and
`V5[t] = Busy`. It also requires a committed concurrent write conflict for
`t` and that object, or `t` in `V3`. It sets `V8[t]` to `Aborted`, `V4[t]` to
`"a"`, `V1[t]` to `<<>>`, and `V5[t]` to `Err`.

A transaction-abort action requires an open transaction with no busy
operation. It sets `V8[t]` to `Aborted`, `V4[t]` to `"a"`, `V1[t]` to `<<>>`,
and `V5[t]` to `Ok`.

A commit action requires an open transaction with no busy operation. It sets
`V8[t]` to `Committed`, `V4[t]` to `"c"`, `V1[t]` to `<<>>`, and `V5[t]` to
`Ok`.

Both abort actions and the commit action leave `V2`, `V9`, `V6`, and `V3`
unchanged. Thus the versions of an aborted transaction stay in `V2`.

## Deadlock and completion

The dependency relation contains a directed edge from a transaction `Ti` to a
different transaction `Tj` when `Ti` is `Open` with `V4[Ti] = "w"` and
`V5[Ti] = Busy`, and `Tj` is an active writer of the object in `V1[Ti]`. A
deadlock-detection action computes the transactions that lie on a cycle of
the dependency relation. It is enabled only when one of them is not in `V3`.
It adds all of them to `V3` and changes no other variable.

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
