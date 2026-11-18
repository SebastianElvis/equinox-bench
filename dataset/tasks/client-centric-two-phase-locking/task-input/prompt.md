# Natural-language formalization task

## Model

Model two concurrent transactions over two resource managers. Each
transaction manager uses two-phase commit for atomicity. Resource managers use
strict locking behavior to produce serializable committed histories. Messages
are stored in a shared set: they are not lost, but their handling order is
nondeterministic.

The exact finite wrapper uses `O4 = {t1, t2}` for transactions and
`O2 = {r1, r2}` for resources. The constants `t3`, `t4`, and `r3` are extra
model values outside these two sets. `O3` is the union of all permutations of
`O4` and all permutations of `O2`.

## State

Expose `V4`, `V5`, `V6`, `V3`, `V8`, `V2`, `V1`,
and `V7`.

`V4` is the set of all sent messages. `V5[t]` is the client-centric
read/write history of transaction `t`. `V6` maps every process to its control
state. `V3`, `V8`, `V2`, `V1`, and `V7` map each resource to its bounded loop
counter, vote set, commit set, abort set, and integer local state.

Transaction-manager control values are `"INIT"`, `"WAIT"`, `"ABORT"`,
`"COMMIT"`, and `"Done"`. Resource-manager control values are `"TR_INIT"`,
`"READY"`, `"STEP"`, and `"Done"`. Initially every transaction manager is at
`"INIT"` and every resource manager is at `"TR_INIT"`.

Each message in `V4` is a record. Its field `"id"` holds the transaction,
and its field `"type"` holds the message type. Messages use these exact type
strings: `"VoteRequest"`, `"VoteCommit"`, `"VoteAbort"`, `"GlobalCommit"`,
and `"GlobalAbort"`. A vote request and a global result have only the fields
`"id"` and `"type"`. A vote reply (`"VoteCommit"` or `"VoteAbort"`) also has
the field `"rm"`, which holds the resource manager that voted.

Each element of a `V5[t]` sequence is a record with fields `"op"`, `"key"`,
and `"value"`. The field `"op"` is `"read"` for a read and `"write"` for a
write. The field `"key"` holds the resource, and the field `"value"` holds the
integer read or written.

Initially the message set is empty, each operation history is empty, every
resource loop counter is five, all resource vote and result sets are empty,
and each resource state is zero.

## Communication

All processes communicate by adding records to the shared `V4` set. Messages
are never removed, lost, or duplicated as separate copies. Guards may handle
eligible messages in any order.

## Transitions

### Transaction managers

At its initial control state, a transaction manager adds a vote request for
itself. It then moves to "WAIT".

At "WAIT", a transaction manager has three choices. If all resources sent
commit votes, it adds a global commit message. If any resource sent an abort
vote, it adds a global abort message. It may also time out nondeterministically
and add a global abort message. Commit moves to "COMMIT". Either abort case
moves to "ABORT".

The abort and commit steps move the transaction manager to `Done`. One
transaction-manager action chooses between these four steps.

### Resource managers

At `"TR_INIT"`, the enabled steps of a resource manager depend on its loop
counter in `V3`.

When its loop counter is at least zero, a resource manager has two choices.
The skip step only moves the resource manager from `"TR_INIT"` to `"STEP"`.
The skip step changes no other variable. The vote step chooses a
transaction that is not in the vote set of the resource. A vote request for
that transaction must be in `V4`. The vote step adds the transaction to the
vote set of the resource. It then either sends a commit vote and moves to
`"READY"`, or sends an abort vote, adds the transaction to the abort set of
the resource, and moves to `"STEP"`.

When its loop counter is below zero, the only step at `"TR_INIT"` moves the
resource manager to `Done`. This step changes no other variable.

At "READY", a resource manager handles a global result for one voted
transaction. A global commit step chooses a transaction in the vote set but
not in the commit set of the resource. A global commit message for that
transaction must be in `V4`. The step adds the transaction to the commit set.
It appends a read of the resource's current value and then a write of the
next value to that transaction's operation history. It also increments the
resource state. A global abort step chooses a transaction in the vote set
but not in the abort set of the resource. A global abort message for that
transaction must be in `V4`. The step adds the transaction to the abort set.
Both cases move to "STEP". Neither case adds a message.

At "STEP", a resource manager decreases its loop counter by one and returns
to `"TR_INIT"`. One resource-manager action chooses between these three
control states.

A terminal action permits stuttering after every process is done. `Next`
chooses a transaction-manager action, a resource-manager action, or this
terminal action.

## Faults

There are no crashes or lost messages. The transaction manager's timeout
branch resolves lock deadlock by aborting.

## Fairness

Apply weak fairness to every transaction manager and resource manager.

## Properties

Check the message types and the resource-set types. Also check the
client-centric transaction histories. The atomicity invariant prevents one
resource from recording a transaction as aborted while another records it as
committed after the transaction manager is done. The serializability invariant
applies the source client-centric definition to the generated operation
histories from an all-zero initial resource state.

The source config checks all four invariants. Its termination property is
present in the source but is not enabled by the config. `O1` prints all
candidate serial executions and returns false only when the history is not
serializable.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `r1`, `r2`, `r3`, `resources`, `t1`, `t2`, `t3`, `t4`, `transactions`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
