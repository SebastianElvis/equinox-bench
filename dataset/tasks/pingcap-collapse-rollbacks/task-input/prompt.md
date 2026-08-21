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

`O13` imposes no fairness.

## Properties

Expose the source type invariant plus write, lock, commit, abort, and rollback
consistency. A transaction cannot have incompatible effective write and
rollback outcomes; a logically deleted rollback is not an active abort
marker; write timestamps remain unique; and snapshot isolation is maintained.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `CLIENT`, `CLIENT_PRIMARY_KEY`, `KEY`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1(c)`, `A2(c)`, `A3(c)`, `A4(c)`, `A5(c)`, `A6(c)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14(m)`, `O15`, `O16`, `O17`, `O18`, `O19`, `O2`, `O20(k, ts)`, `O21(k, commit_ts)`, `O22(c)`, `O23(k, ts)`, `O24`, `O25(w, ts)`, `O26(c)`, `O27(kw, ts)`, `O28(k, ts)`, `O29(k, ts)`, `O3`, `O30(w)`, `O31(k, ts)`, `O32(k, ts)`, `O33(k, ts)`, `O34(k, ts)`, `O35(ws, ts)`, `O36(k, ts)`, `O37(w, ts)`, `O38(l, ts)`, `O39`, `O4`, `O40(c)`, `O41(k, start_ts, primary)`, `O42(seq, e)`, `O43(c)`, `O44(ws, ts)`, `O5`, `O6`, `O7`, `O8`, `O9`

## Deliverables

Write an executable `Solution.tla` module implementing this protocol.
