# Natural-language formalization task

## Model

Model TiKV's Percolator transaction protocol over finite `KEY` and `CLIENT`
sets. Each client has a designated primary key. A single monotonically
increasing timestamp service assigns unique transaction start and commit
timestamps. Values are abstracted away; only their version timestamps matter.

For the supplied small configuration, declare the model-value constants
`c1`, `c2`, and `c3`. Define `Key` as the integers from 1 through 3. Define
`Client` as these three model values. Define `ClientPrimaryKey` so that each
client maps to key 1.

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

- `A6(c)` allocates a fresh start timestamp, initializes the transaction's
  primary and secondary key sets, and enters its read/prewrite lifecycle.
- `A4(c)` reads the latest committed version not newer than the start
  timestamp. Before reading it resolves a stale lock whose start timestamp is
  no later than the reader's timestamp.
- `A5(c)` writes provisional data and locks each pending key, rejecting
  write conflict with a version committed after the transaction started. The
  primary lock identifies transaction outcome for secondary cleanup.
- `A3(c)` first commits the primary at a fresh commit timestamp, then
  commits secondaries with the same outcome. Committing removes provisional
  data and locks and appends one write record.
- `A1(c)` removes the transaction's provisional versions and locks.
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

`O16` constrains every state component. Locks and provisional data
must correspond; a committed primary determines every secondary outcome; an
aborted transaction has no surviving provisional state; committed versions
are unique by both start and commit timestamp; and `O15`
requires every read to observe a consistent timestamp snapshot.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `CLIENT`, `CLIENT_PRIMARY_KEY`, `KEY`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1(c)`, `A2(c)`, `A3(c)`, `A4(c)`, `A5(c)`, `A6(c)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14(m)`, `O15`, `O16`, `O17`, `O18(k, ts)`, `O19(k, commit_ts)`, `O2`, `O20(c)`, `O21(k, ts)`, `O22`, `O23(c)`, `O24(k, ts)`, `O25(k, ts)`, `O26(k, ts)`, `O27(k, ts)`, `O28(k, ts)`, `O29(l, ts)`, `O3`, `O30`, `O31(c)`, `O32(k, start_ts, primary)`, `O33(c)`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9`

## Deliverables

Write an executable `Solution.tla` module implementing this protocol.
