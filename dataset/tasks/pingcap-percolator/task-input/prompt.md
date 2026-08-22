# Natural-language formalization task

## Model

Model TiKV's Percolator transaction protocol over finite `KEY` and `CLIENT`
sets. Each client has a designated primary key. A single monotonically
increasing timestamp service assigns unique transaction start and commit
timestamps. Values are abstracted away; only their version timestamps matter.

## State

`V1`, `V2`, and `V3` map each client to its keys, lifecycle state, and
timestamps. The key record contains a primary key, all other keys as
secondaries, and all keys as pending. `V4`, `V6`, and `V8` map each key to its
provisional versions, lock set, and committed-version sequence. `V5` and `V7`
map each key to its greatest read timestamp and snapshot-isolation flag. `V9`
is the next timestamp.

Initially `V9` is zero, all clients are in `"init"`, all timestamps are zero,
and every key history and lock set is empty. Every read timestamp is zero, and
every snapshot-isolation flag is true.

## Communication

The source abstracts RPCs as atomic client operations on shared key state.
Asynchronous failure appears as a client stopping between primary and
secondary operations, leaving locks for another transaction to resolve.

## Transitions

- `A6(c)` increments `V9`, stores that value as the start timestamp, and moves
  a client from `"init"` to `"working"`.
- `A4(c)` either moves a working client to `"prewriting"`, cleans one stale
  primary or secondary lock, or updates one key's greatest read timestamp.
- `A5(c)` locks one pending key when pending keys remain. It locks the primary
  first. A key can lock only when it has no lock and no committed version with
  a commit timestamp at least equal to the transaction start timestamp. When
  no key remains, the action allocates the commit timestamp and moves the
  client to `"committing"`.
- `A3(c)` commits only the primary. It removes the primary lock, appends the
  write record, updates the snapshot flag, and moves the client to
  `"committed"`.
- `A1(c)` moves any client that is not committed to `"aborted"`. It leaves
  all provisional data and locks for later cleanup.
- `A2(c)` is the disjunction of `A1(c)` and `A3(c)` through `A6(c)`.
- Resolving a secondary lock commits it if the primary write exists;
  otherwise it rolls the secondary back. Resolving an uncommitted primary
  always rolls back.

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
