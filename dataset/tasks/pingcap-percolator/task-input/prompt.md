# Natural-language formalization task

## Model

Model a distributed snapshot-isolation transaction protocol with a primary
lock over finite `KEY` and `CLIENT` sets. Each client has a designated primary key. A single monotonically
increasing timestamp service assigns unique transaction start and commit
timestamps. Values are abstracted away; only their version timestamps matter.

## State

`V1`, `V2`, and `V3` map each client to its keys, lifecycle state, and
timestamps. The key record contains a primary key, all other keys as
secondaries, and all keys as pending. `V4`, `V6`, and `V8` map each key to its
provisional versions, lock set, and committed-version sequence. `V5` and `V7`
map each key to its greatest read timestamp and snapshot-isolation flag. `V9`
is the next timestamp.

Each `V1` entry is a record with exactly the fields `"primary"`,
`"secondary"`, and `"pending"`. Each `V3` entry is a record with exactly the
fields `"start_ts"` and `"commit_ts"`. Each element of a `V4` set is a record
with the single field `"ts"`, which holds the start timestamp of the writing
transaction. Each lock in a `V6` set is a record with exactly the fields
`"ts"` and `"primary"`. The field `"ts"` holds the start timestamp, and the
field `"primary"` holds the primary key of the transaction. Primary and
secondary locks have the same form. A lock is a primary lock when its
`"primary"` field equals the key that holds it. Each element of a `V8`
sequence is a record with exactly the fields `"ts"` and `"start_ts"`. The
field `"ts"` holds the commit timestamp.

Initially `V9` is zero, all clients are in `"init"`, all timestamps are zero,
and every key history and lock set is empty. Initially the `"primary"` field
of a client's `V1` entry is the client's designated primary key. The
`"secondary"` field holds every other key in `KEY`. The `"pending"` field
holds every key in `KEY`. Every read timestamp is zero, and
every snapshot-isolation flag is true.

## Communication

The source abstracts RPCs as atomic client operations on shared key state.
Asynchronous failure appears as a client stopping between primary and
secondary operations, leaving locks for another transaction to resolve.

## Transitions

A lock is stale for a client when the lock's `"ts"` is at most the client's
start timestamp. When a commit appends a record with commit timestamp `t` to
the `V8` sequence of a key `k`, the commit sets `V7[k]` to `FALSE` if `V5[k]`
is at least `t`. Otherwise `V7[k]` does not change.

- `A6(c)` moves a client from `"init"` to `"working"`. It increments `V9` and
  stores the new value as the start timestamp.
- `A4(c)` needs a `"working"` client. It does one of three things. It can
  move the client to `"prewriting"`. It can clean one stale lock. It can read
  one key.
- The read step picks the client's primary key or one of its secondary keys.
  The key must have no stale lock for the client, and its `V5` entry must be
  below the client's start timestamp. The read step sets that `V5` entry to
  the client's start timestamp.
- The cleanup step picks the client's primary key or one of its secondary
  keys that holds a stale lock `l` for the client. When `l` is a primary
  lock, the step removes `l` and the `V4` version with `"ts"` equal to the
  `"ts"` of `l` from that key. When `l` is a secondary lock, the step looks
  for `V8` records of the primary key of `l` whose `"start_ts"` equals the
  `"ts"` of `l`. If such a record exists, the step removes `l`, appends that
  record to the `V8` sequence of the locked key, and updates `V7` as above.
  If no such record exists and the primary key of `l` still holds a lock with
  the same `"ts"`, the step removes that primary lock and the matching `V4`
  version from the primary key. The secondary lock stays. Otherwise the step
  removes `l` and the matching `V4` version from the locked key.
- `A5(c)` needs a `"prewriting"` client. When pending keys remain, it locks
  one pending key. When the primary key is pending, only the primary key can
  lock. Otherwise any pending key can lock. A key can lock only when it has no
  lock and no committed version with a commit timestamp at least equal to the
  transaction start timestamp. A lock step adds the lock with the client's
  start timestamp and primary key to `V6`. It adds the record with the start
  timestamp to `V4`. It removes the key from the pending keys. When no key
  remains, the action increments `V9`, stores the new value as the commit
  timestamp, and moves the client to `"committing"`.
- `A3(c)` needs a `"committing"` client. The primary key must still hold a
  lock whose `"ts"` equals the client's start timestamp. `A3(c)` commits only
  the primary. It removes the client's primary lock and appends the record
  with the commit timestamp and the start timestamp to the primary's `V8`
  sequence. It updates `V7` as above and moves the client to `"committed"`.
- `A1(c)` moves any client that is not committed to `"aborted"`. It leaves
  all provisional data and locks for later cleanup.
- `A2(c)` is the disjunction of `A1(c)` and `A3(c)` through `A6(c)`.
- Each step changes only the variables and entries that its description
  names.

## Faults

Clients may stop at any intermediate state, leaving stale locks. The model has
no Byzantine server, timestamp regression, or committed-version loss.

## Fairness

`O13` has no fairness and permits indefinitely abandoned
transactions and stuttering.

## Properties

`O16` is the conjunction of the nine type invariants `O2`, `O3`, `O4`, `O6`,
`O7`, `O8`, `O9`, `O10`, and `O12`. `O17` orders committed versions and
requires each commit timestamp to exceed its start timestamp. `O11` permits
at most one lock per key and constrains the locks of a committing client.
`O5` constrains the primary and secondary outcomes of a committed client.
`O1` prevents an aborted client with a commit timestamp from having a
committed primary. `O15` requires every `V7` entry to remain true.

`O14(m)` returns the range of function or sequence `m`. `O18(k, ts)` tests
whether a key can lock. `O19(k, commit_ts)` updates its snapshot flag.
`O20(c)` and `O21(k, ts)` perform client and key stale-lock cleanup. `O22` and
`O30` are the client-variable and key-variable tuples. `O23(c)` commits a
primary. `O24(k, ts)` and `O25(k, ts)` find writes by commit and start
timestamp. `O26(k, ts)` and `O27(k, ts)` test for equal and no-later locks.
`O28(k, ts)` and `O29(l, ts)` test for stale locks. `O31(c)` locks the next
pending key. `O32(k, start_ts, primary)` installs one lock and provisional
version. `O33(c)` performs one read-timestamp update. `O13` is the behavior
formula `Init /\ [][Next]_vars` with the complete variable tuple.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `CLIENT`, `CLIENT_PRIMARY_KEY`, `KEY`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1(c)`, `A2(c)`, `A3(c)`, `A4(c)`, `A5(c)`, `A6(c)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14(m)`, `O15`, `O16`, `O17`, `O18(k, ts)`, `O19(k, commit_ts)`, `O2`, `O20(c)`, `O21(k, ts)`, `O22`, `O23(c)`, `O24(k, ts)`, `O25(k, ts)`, `O26(k, ts)`, `O27(k, ts)`, `O28(k, ts)`, `O29(l, ts)`, `O3`, `O30`, `O31(c)`, `O32(k, start_ts, primary)`, `O33(c)`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
