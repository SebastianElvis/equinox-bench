# Natural-language formalization task

## Model

Model two concurrent transactions over two resource managers. Each
transaction manager uses two-phase commit for atomicity. Resource managers use
strict locking behavior to produce serializable committed histories. Messages
are stored in a shared set: they are not lost, but their handling order is
nondeterministic.

The exact finite wrapper uses transactions `t1` and `t2`, and resources `r1`
and `r2`.

## State

Expose `msgs`, `operations`, `pc`, `maxTxs`, `voted`, `committed`, `aborted`,
and `state`.

`msgs` is the set of all sent messages. `operations[t]` is the client-centric
read/write history of transaction `t`. Each resource has a bounded loop
counter, its vote set, commit set, abort set, and integer local state.

Transaction-manager control values are `INIT`, `WAIT`, `ABORT`, `COMMIT`, and
`Done`. Resource-manager control values are `TR_INIT`, `READY`, `STEP`, and
`Done`.

Messages use these exact type strings: `VoteRequest`, `VoteCommit`,
`VoteAbort`, `GlobalCommit`, and `GlobalAbort`. Vote replies also identify the
resource manager.

Initially the message set is empty, each operation history is empty, every
resource loop counter is five, all resource vote and result sets are empty,
and each resource state is zero.

## Communication

All processes communicate by adding records to the shared `msgs` set. Messages
are never removed, lost, or duplicated as separate copies. Guards may handle
eligible messages in any order.

## Transitions

### Transaction managers

`INIT(self)` adds a vote request for transaction `self` and moves it to
`WAIT`.

`WAIT(self)` has three choices. If all resources sent commit votes, it adds a
global commit message. If any resource sent an abort vote, it adds a global
abort message. It may also time out nondeterministically and add a global
abort message. Commit moves to `COMMIT`; either abort case moves to `ABORT`.

`ABORT(self)` and `COMMIT(self)` move the transaction manager to `Done`.
`tm(self)` is the choice of these four actions.

### Resource managers

`TR_INIT(self)` either skips the current loop iteration or handles a vote
request from a transaction not yet voted on. It may send a commit vote and
move to `READY`, or send an abort vote, record the abort, and move to `STEP`.
When its loop count is below zero, it moves to `Done`.

`READY(self)` handles a global result for one voted transaction. A global
commit records the transaction as committed, appends a read of the resource's
current value followed by a write of the next value to that transaction's
operation history, and increments the resource state. A global abort records
the transaction as aborted. Both cases move to `STEP`.

`STEP(self)` decreases the resource loop counter and returns to `TR_INIT`.
`tr(self)` is the choice of the three resource actions.

`Terminating` permits stuttering after every process is done. `Next` chooses a
transaction-manager action, a resource-manager action, or `Terminating`.

## Faults

There are no crashes or lost messages. The transaction manager's timeout
branch resolves lock deadlock by aborting.

## Fairness

`Spec` applies weak fairness to every transaction manager and resource
manager.

## Properties

`TypeOK` checks the message and resource-set types. `CCTypeOK` checks the
client-centric transaction histories. `Atomicity` prevents one resource from
recording a transaction as aborted while another records it as committed once
the transaction manager is done. `Serializable` applies the source
client-centric serializability definition to the generated operation
histories from an all-zero initial resource state.

The upstream config checks all four invariants. Its termination property is
present in the source but is not enabled by the config.

## Observable interface

Expose these exact source names:

- Constants and finite wrapper: `transactions`, `resources`, `t1`, `t2`,
  `t3`, `t4`, `r1`, `r2`, `r3`, `mc_transactions`, `mc_resources`, `mc_symm`
- Variables: `msgs`, `operations`, `pc`, `maxTxs`, `voted`, `committed`,
  `aborted`, `state`
- Actions: `INIT(self)`, `WAIT(self)`, `ABORT(self)`, `COMMIT(self)`,
  `tm(self)`, `TR_INIT(self)`, `READY(self)`, `STEP(self)`, `tr(self)`,
  `Terminating`
- Operators: `InitialState`, `w(k,v)`, `r(k,v)`, `ccTransactions`, `vars`,
  `ProcSet`, `Init`, `Next`, `Spec`, `Termination`, `TypeOK`, `CCTypeOK`,
  `Atomicity`, `Serializable`,
  `SnapshotIsolation`, `ReadCommitted`, `ReadUncommitted`,
  `AllTransactionsFinish`, `SerializabilityDebug`

Do not rename or omit these names. You may add helper operators and auxiliary
variables.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. It must
support the exact upstream finite config and its four configured invariants.

## Source record
This prompt paraphrases the pinned
[model-checking wrapper](https://github.com/cwi-swat/tla-ci/blob/da10d932270879f5e9d21eb3ed192b2d57d99109/ClientCentric2PL_MC.tla),
[protocol model](https://github.com/cwi-swat/tla-ci/blob/da10d932270879f5e9d21eb3ed192b2d57d99109/ClientCentric2PL.tla),
[configuration](https://github.com/cwi-swat/tla-ci/blob/da10d932270879f5e9d21eb3ed192b2d57d99109/ClientCentric2PL_MC.cfg),
and [ASYDE 2020 paper](https://doi.org/10.1007/978-3-030-67220-1_4).
