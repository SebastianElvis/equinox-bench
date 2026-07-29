# Natural-language formalization task

## Model

Model the TiKV Percolator protocol with collapseable rollback records. Finite
keys and clients are given, each client has one primary, and a monotone
timestamp service allocates unique start and commit timestamps.

## State

Maintain the ordinary Percolator client lifecycle, timestamp, primary,
secondary, and pending-key state. Each key has provisional data, a lock, and
an ordered write history containing either committed writes or rollback
records. A rollback carries its start timestamp and a logical-deletion flag.
Track snapshot-read timestamps and snapshot-isolation status per key.

Initially clients are idle and every key history, lock, and provisional-data
set is empty.

## Communication

Operations are atomic shared-state abstractions of TiKV RPCs. A stopped client
may leave locks and provisional data. Later reads or writes clean them through
the primary-lock protocol.

## Transitions

- Start, read, prewrite, primary commit, secondary commit, and abort follow
  Percolator's two-phase transaction protocol.
- Rolling back a transaction appends a rollback record for its start
  timestamp, preventing a delayed prewrite from resurrecting that transaction.
- When a legitimate later prewrite encounters a rollback at its own start
  timestamp, the protocol may collapse that rollback by marking it logically
  deleted, then proceed. Protected or still-live rollback records must not be
  collapsed.
- Reads and lock cleanup ignore logically deleted rollbacks but preserve
  visible committed-version ordering.
- Secondary resolution follows the primary: commit if a primary write exists,
  otherwise roll back.

## Faults

Delayed prewrite, commit, cleanup, and rollback operations may arrive after
another client has resolved the transaction. The logical-deletion mechanism
must distinguish safe rollback collapse from transaction resurrection.

## Fairness

`PercolatorSpec` imposes no fairness.

## Properties

Expose the source type invariant plus write, lock, commit, abort, and rollback
consistency. A transaction cannot have incompatible effective write and
rollback outcomes; a logically deleted rollback is not an active abort
marker; write timestamps remain unique; and snapshot isolation is maintained.

## Observable Interface

- Constants: `KEY, CLIENT, CLIENT_PRIMARY_KEY`
- Variables: `next_ts, client_state, client_ts, client_key, key_data,
  key_lock, key_write, key_last_read_ts, key_si`
- Required operators: `Init, Next, PercolatorSpec, TypeInvariant,
  WriteConsistency, LockConsistency, CommittedConsistency,
  AbortedConsistency, RollbackConsistency, UniqueWrite, SnapshotIsolation`
- Required actions: `Start(c), Get(c), Prewrite(c), Commit(c), Abort(c),
  ClientOp(c)`

Names and parameter order are exact.

## Deliverables

Write an executable `Solution.tla` module implementing this protocol.

## Source record
- https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/CollapseRollbacks/CollapseRollbacks.tla
- https://github.com/pingcap/tla-plus/tree/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/CollapseRollbacks
