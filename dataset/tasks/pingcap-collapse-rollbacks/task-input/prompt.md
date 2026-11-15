# Natural-language formalization task

## Model

Model a lock-based two-phase-commit transaction protocol over a multi-version
key-value store, with collapsible rollback records. Finite keys and clients
are given, each client has one primary, and a monotone timestamp service
allocates unique start and commit timestamps.

## State

`V1`, `V2`, and `V3` map each client to its keys, lifecycle state, and
timestamps. Each value in `V1` is a record with fields `"primary"`,
`"secondary"`, and `"pending"`. The `"primary"` field holds the configured
primary key. The `"secondary"` field holds the set of all other keys. The
`"pending"` field holds the set of keys that the client has not yet locked;
it initially holds all keys. Each value in `V3` is a record with fields
`"start_ts"` and `"commit_ts"`.

`V2` maps each client to one of six string values:

- `"init"`: the client has no start timestamp yet.
- `"working"`: `A6(c)` allocated the start timestamp. The client can read
  keys, clean stale locks, or enter prewrite (`A4(c)`).
- `"prewriting"`: the client locks pending keys (`A5(c)`).
- `"committing"`: the client locked all keys and allocated the commit
  timestamp. It waits to commit the primary (`A3(c)`).
- `"committed"`: the client committed the primary.
- `"aborted"`: `A1(c)` stopped the client.

`V4`, `V6`, and `V8` map each key to its provisional versions, lock set, and
ordered write history. Each provisional version in `V4` is a record with the
single field `"ts"`, which holds the transaction start timestamp. Each lock
in `V6` is a record with fields `"ts"` and `"primary"`. The `"ts"` field holds
the transaction start timestamp, and the `"primary"` field holds the primary
key of the transaction.

Each element of `V8` is a write record or a rollback record. A write record
has fields `"ts"`, `"type"`, `"start_ts"`, and `"is_deleted"`. Its `"ts"`
field holds the commit timestamp, its `"type"` field is `"write"`, its
`"start_ts"` field holds the start timestamp, and its `"is_deleted"` field is
the deletion flag. A rollback record has fields `"ts"`, `"type"`, and
`"is_deleted"`. Its `"ts"` field holds the start timestamp of the rolled-back
transaction, its `"type"` field is `"rollback"`, and its `"is_deleted"` field
is the deletion flag. `V5` and `V7` map each key to its greatest read
timestamp and snapshot-isolation flag. `V9` is the next timestamp.

Initially `V9` is zero, all clients are in `"init"`, all timestamps are zero,
and every key history, lock set, and provisional-data set is empty. Every read
timestamp is zero, and every snapshot-isolation flag is true.

## Communication

Operations are atomic shared-state abstractions of storage-server requests. A stopped client
may leave locks and provisional data. Later reads or writes clean them through
the primary-lock protocol.

## Transitions

- `A6(c)` requires `"init"`. It increases `V9` by one, stores the new `V9`
  value as the start timestamp of `c`, and moves `c` to `"working"`. The first
  allocated timestamp is therefore 1.
- `A4(c)` requires `"working"`. It takes exactly one of three branches. The
  prewrite branch only moves `c` to `"prewriting"`. The cleanup branch cleans
  one stale lock, as described below. The read branch picks one key of `c`
  that has no lock with `ts` at most the start timestamp of `c` and whose `V5`
  value is below that start timestamp. It sets the `V5` value of that key to
  the start timestamp. The cleanup and read branches leave `V1`, `V2`, `V3`,
  and `V9` unchanged.
- `A5(c)` requires `"prewriting"`. If the pending set of `c` is empty, it
  increases `V9` by one, stores the new `V9` value as the commit timestamp of
  `c`, and moves `c` to `"committing"`. Otherwise it locks one pending key
  that can lock, as described below, and leaves `V2`, `V3`, and `V9`
  unchanged.
- `A3(c)` requires `"committing"`. It also requires that the primary key of
  `c` still holds a lock whose `ts` equals the start timestamp of `c`. It
  removes that lock, appends a write record with the commit and start
  timestamps of `c` and deletion flag false to the primary history, applies
  the snapshot check below, and moves `c` to `"committed"`. It commits only
  the primary.
- `A1(c)` requires a client state other than `"committed"`. It only moves the
  client to `"aborted"`; it leaves cleanup to later clients.
- `A2(c)` is the disjunction of these five actions.
- A key can lock at a start timestamp when its lock set is empty and its
  history has no record, deleted or not, whose `ts` is at least that start
  timestamp. Locking removes the key from the pending set. It adds a lock with
  the start timestamp and the primary key of `c` to `V6`, and it adds a
  provisional version with the start timestamp to `V4`.
- The snapshot check for key `k` at a commit timestamp sets `V7[k]` to false
  when `V5[k]` is at least that commit timestamp. Otherwise it leaves `V7`
  unchanged. Only `A3(c)` and the commit branch of secondary resolution apply
  the snapshot check. Every other step leaves `V7` unchanged.

Cleanup:

- A lock is stale for `c` exactly when its `ts` is at most the start
  timestamp of `c`. The state of the client that owns the lock does not
  matter.
- The cleanup branch picks one key of `c` and one stale lock on that key.
- A lock whose `"primary"` field equals its own key is a primary lock. The
  step erases it on that key.
- For a secondary lock, the step looks for a write record on the primary key
  of the lock whose `"start_ts"` equals the lock `ts`. If such a write exists,
  the step removes the secondary lock, appends that same write record to the
  secondary history, and applies the snapshot check at the write `ts`. It
  leaves `V4` unchanged.
- If no such write exists, and the primary key of the lock has no rollback
  with deletion flag false at the lock `ts`, the step erases the same lock
  record on the primary key. A primary lock of the same transaction is equal
  to that record. The secondary lock stays in place.
- If no such write exists, and the primary key already has such an active
  rollback, the step erases the lock on the secondary key.
- Erasing lock `l` on key `k` removes the provisional version with
  `ts = l.ts` from `V4[k]`, removes `l` from `V6[k]`, and records a rollback
  at `l.ts` in the history of `k`. Each removal has no effect when the item is
  absent. Erasure leaves `V5` and `V7` unchanged.
- Recording a rollback at timestamp `ts` first checks for a deleted rollback
  with the same `ts`. If none exists, the step finds the record with deletion
  flag false and greatest `ts` among the records whose `ts` is no greater
  than `ts`. It logically deletes that record only when the record is a
  rollback. Then it appends a new rollback record at `ts` with deletion flag
  false.
- Logical deletion replaces each occurrence of the record with a record that
  has only the fields `"ts"`, `"type"`, and `"is_deleted"`, the same `ts` and
  type, and deletion flag true.
- If a deleted rollback already has the same timestamp, the source update
  keeps that record and reconstructs every other record with its `ts`, type,
  and a false deletion flag. A reconstructed record has only the fields
  `"ts"`, `"type"`, and `"is_deleted"`, so a reconstructed write record has no
  `"start_ts"` field. The update appends no new record in this case.

## Faults

Delayed prewrite, commit, cleanup, and rollback operations may arrive after
another client has resolved the transaction. The logical-deletion mechanism
must distinguish safe rollback collapse from transaction resurrection.

## Fairness

`O13` imposes no fairness.

## Properties

`O17` is the conjunction of the nine type invariants `O2`, `O3`, `O4`, `O6`,
`O7`, `O8`, `O9`, `O10`, and `O12`. `O19` orders committed writes and requires
each commit timestamp to exceed its start timestamp. `O11`, `O5`, and `O1`
constrain locks, committed clients, and aborted clients. `O15` prevents a
positive start timestamp from having both a write and any rollback. `O18`
requires unique effective start timestamps per key. `O16` requires every
snapshot-isolation flag to remain true.

`O14(m)` returns the range of `m`. `O20(k, ts)` tests whether a key can lock.
`O21(k, commit_ts)` updates the snapshot flag. `O22(c)` and `O23(k, ts)` clean
stale locks. `O24` and `O39` are the client-variable and key-variable tuples.
`O25(w, ts)` collapses the latest eligible rollback. `O26(c)` commits a
primary. `O27(kw, ts)` returns active records no later than `ts`. `O28(k, ts)`
and `O29(k, ts)` find writes by commit and start timestamp. `O30(w)` chooses a
record with maximal `ts`. `O31(k, ts)` and `O32(k, ts)` test for equal and
no-later locks. `O33(k, ts)`, `O34(k, ts)`, and `O35(ws, ts)` test for any,
active, and deleted rollbacks. `O36(k, ts)` and `O38(l, ts)` test for stale
locks. `O37(w, ts)` tests for a deleted rollback. `O40(c)` locks one pending
key. `O41(k, start_ts, primary)` installs one lock and provisional version.
`O42(seq, e)` marks each occurrence of `e` deleted. `O43(c)` performs one
read-timestamp update. `O44(ws, ts)` records a rollback. `O13` is
`Init /\ [][Next]_vars` with the complete variable tuple.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `CLIENT`, `CLIENT_PRIMARY_KEY`, `KEY`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1(c)`, `A2(c)`, `A3(c)`, `A4(c)`, `A5(c)`, `A6(c)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14(m)`, `O15`, `O16`, `O17`, `O18`, `O19`, `O2`, `O20(k, ts)`, `O21(k, commit_ts)`, `O22(c)`, `O23(k, ts)`, `O24`, `O25(w, ts)`, `O26(c)`, `O27(kw, ts)`, `O28(k, ts)`, `O29(k, ts)`, `O3`, `O30(w)`, `O31(k, ts)`, `O32(k, ts)`, `O33(k, ts)`, `O34(k, ts)`, `O35(ws, ts)`, `O36(k, ts)`, `O37(w, ts)`, `O38(l, ts)`, `O39`, `O4`, `O40(c)`, `O41(k, start_ts, primary)`, `O42(seq, e)`, `O43(c)`, `O44(ws, ts)`, `O5`, `O6`, `O7`, `O8`, `O9`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
