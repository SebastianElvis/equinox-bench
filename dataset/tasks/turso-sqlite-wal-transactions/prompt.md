# Natural-language formalization task

## Model

Model the transaction concurrency control of SQLite in write-ahead log mode.
The database has several connections, one committed WAL version, and an
exclusive write lock. Several connections may read at the same time, but at
most one connection may write.

Use the exact finite scope from the supplied task configuration: five
connections named `c1` through `c5`, version numbers from zero through seven,
and the distinct no-writer value `NOWRITER`.

## State

Expose four state variables.

- `txState` maps every connection to `Idle`, `Reading`, or `Writing`.
- `mxFrame` is the current committed WAL version.
- `txSnapshot` maps every connection to its visible WAL version.
- `writeLock` is either one connection or the no-writer value.

Initially, every connection is idle, the committed version is zero, every
snapshot is zero, and no connection holds the write lock.

## Communication

There are no messages. Connections interact through the committed WAL
version and the exclusive write lock. A reader keeps the version it observed
when its transaction began. A committed writer advances the global version.

## Transitions

Preserve these exact source action boundaries and parameters.

- `BeginRead(c)` applies only to an idle connection. It changes that
  connection to reading and records the current committed version in its
  snapshot. It does not change the lock or committed version.
- `BeginWrite(c)` applies only to an idle connection when the write lock is
  free. It changes that connection to writing, gives it the write lock, and
  records the current committed version in its snapshot. It does not advance
  the committed version.
- `UpgradeToWrite(c)` applies only to a reading connection when the write lock
  is free and the connection's snapshot still equals the current committed
  version. It changes that connection to writing and gives it the lock. It
  does not change any snapshot or the committed version.
- `CommitRead(c)` applies only to a reading connection and returns it to idle.
  It changes nothing else.
- `CommitWrite(c)` applies only to the writing connection that holds the lock,
  and only while another bounded version is available. It returns the
  connection to reading, releases the lock, advances the committed version by
  one, and updates that connection's snapshot to the new version.
- `RollbackRead(c)` applies only to a reading connection and returns it to
  idle. It changes nothing else.
- `RollbackWrite(c)` applies only to the writing connection that holds the
  lock. It returns the connection to reading and releases the lock without
  changing the committed version or any snapshot.

`Next` chooses one of these seven actions for one connection. `Spec` starts in
`Init`, repeatedly permits `Next`, and permits stuttering over all four state
variables.

## Faults

Do not model crashes, checkpointing, WAL truncation, busy-return states,
separate databases, or disk faults. A stale reader cannot upgrade because its
upgrade action is disabled. Rollback is modeled explicitly for both read and
write transactions.

## Fairness

The source specification has no fairness condition. Do not add one.

## Properties

Expose the exact source properties.

- `TypeOK` checks the domains of all four state variables.
- `SingleWriter` requires at most one connection to be writing.
- `WriteLockConsistency` requires a connection to be writing exactly when it
  holds the write lock.
- `SnapshotValidity` requires every active transaction's snapshot to be no
  newer than the committed version.
- `NoFutureReads` requires every connection's snapshot, including an idle
  connection's snapshot, to be no newer than the committed version.

The supplied finite configuration checks all five properties as invariants.

## Observable Interface

Expose exactly:

- Constants: `Connections`, `MaxVersion`, `NoWriter`
- Variables: `txState`, `mxFrame`, `txSnapshot`, `writeLock`
- Actions: `BeginRead(c)`, `BeginWrite(c)`, `UpgradeToWrite(c)`,
  `CommitRead(c)`, `CommitWrite(c)`, `RollbackRead(c)`, `RollbackWrite(c)`
- Operators: `vars`, `TypeOK`, `SingleWriter`, `WriteLockConsistency`,
  `SnapshotValidity`, `NoFutureReads`, `Init`, `Next`, `Spec`

Names and action parameter order are exact. You may add helper operators and
auxiliary state, but the required observable state and behavior must remain
available under these names.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. Preserve
the exact observable names and action parameters. Auxiliary local modules are
allowed.

## Source record
This task is grounded only in the pinned upstream
[model](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx/SqliteTx.tla),
[configuration](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx/SqliteTx.cfg),
and [documentation](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx/README.md).
