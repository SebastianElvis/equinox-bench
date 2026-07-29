# Natural-language formalization task

## Model

Model TiKV's Percolator transaction protocol over finite `KEY` and `CLIENT`
sets. Each client has a designated primary key. A single monotonically
increasing timestamp service assigns unique transaction start and commit
timestamps. Values are abstracted away; only their version timestamps matter.

## State

For each client record lifecycle state, start/commit timestamps, primary and
secondary keys, and pending prewrites. For each key record uncommitted data
versions, at most one logical lock identified by start timestamp and primary,
and an ordered sequence of committed versions. Auxiliary per-key state records
the greatest snapshot read timestamp and whether snapshot isolation has held.

Initially the timestamp service value is positive, all clients are idle, and every key's data,
lock, and write histories are empty.

## Communication

The source abstracts RPCs as atomic client operations on shared key state.
Asynchronous failure appears as a client stopping between primary and
secondary operations, leaving locks for another transaction to resolve.

## Transitions

- `Start(c)` allocates a fresh start timestamp, initializes the transaction's
  primary and secondary key sets, and enters its read/prewrite lifecycle.
- `Get(c)` reads the latest committed version not newer than the start
  timestamp. Before reading it resolves a stale lock whose start timestamp is
  no later than the reader's timestamp.
- `Prewrite(c)` writes provisional data and locks each pending key, rejecting
  write conflict with a version committed after the transaction started. The
  primary lock identifies transaction outcome for secondary cleanup.
- `Commit(c)` first commits the primary at a fresh commit timestamp, then
  commits secondaries with the same outcome. Committing removes provisional
  data and locks and appends one write record.
- `Abort(c)` removes the transaction's provisional versions and locks.
- Resolving a secondary lock commits it if the primary write exists;
  otherwise it rolls the secondary back. Resolving an uncommitted primary
  always rolls back.

## Faults

Clients may stop at any intermediate state, leaving stale locks. The model has
no Byzantine server, timestamp regression, or committed-version loss.

## Fairness

`PercolatorSpec` has no fairness and permits indefinitely abandoned
transactions and stuttering.

## Properties

`TypeInvariant` constrains every state component. Locks and provisional data
must correspond; a committed primary determines every secondary outcome; an
aborted transaction has no surviving provisional state; committed versions
are unique by both start and commit timestamp; and `SnapshotIsolation`
requires every read to observe a consistent timestamp snapshot.

## Observable Interface

- Constants: `KEY, CLIENT, CLIENT_PRIMARY_KEY`
- Variables: `next_ts, client_state, client_ts, client_key, key_data,
  key_lock, key_write, key_last_read_ts, key_si`
- Required operators: `Init, Next, PercolatorSpec, TypeInvariant,
  WriteConsistency, LockConsistency, CommittedConsistency,
  AbortedConsistency, SnapshotIsolation`
- Required actions: `Start(c), Get(c), Prewrite(c), Commit(c), Abort(c),
  ClientOp(c)`

Names and parameter order are exact.

## Deliverables

Write an executable `Solution.tla` module implementing this protocol.

## Source record
- https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/Percolator/Percolator.tla
- https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/Percolator/README.md
