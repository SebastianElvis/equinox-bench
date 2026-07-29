# Natural-language formalization task

## Model

Specify TiKV distributed transactions with finite optimistic and pessimistic
client sets and finite keys. Each client has declared read/write keys and one
primary. A monotone timestamp service supplies start, commit, for-update, and
minimum-commit timestamps.

## State

Keep grow-only sets of every request and response ever sent. Per key record
multi-version provisional data, at most one lock with primary, start
timestamp, and lock type, and ordered commit/rollback history. Per client
record stage, timestamps, pending read/lock/prewrite keys, and observed
versions. Record the next timestamp.

## Communication

Clients send read, pessimistic-lock, prewrite, commit, status-check, and
resolve-lock requests. Servers may respond in any order; a lost message is
equivalent to one never selected from the history. Duplicate receipt must be
idempotent. Responses carry transaction timestamps and explicit conflict,
commit, rollback, or retry outcomes.

## Transitions

- Optimistic clients read snapshot versions and then prewrite. Pessimistic
  clients first acquire locks at a for-update timestamp and transform them to
  prewrite locks.
- Prewrite rejects write conflict, respects protected rollback records, and
  advances minimum commit time as required by concurrent reads/locks.
- The client commits its primary at an allowed commit timestamp, then commits
  secondaries. An indeterminate primary commit triggers status checking and
  retry.
- A resolver checks the primary transaction status. If committed it resolves
  all secondaries with the same commit timestamp; if rolled back it removes
  locks/data and installs the correct rollback records.
- Server-side reads resolve blocking locks or return a snapshot value without
  violating minimum-commit constraints.

## Faults

Messages can be lost, duplicated, delayed, or reordered. Clients can stop
mid-transaction. Stale commits, protected rollbacks, and lock-resolution races
must be handled without divergent outcomes.

## Fairness

`Spec` has no fairness; it is a safety model over all admissible message
histories.

## Properties

`TypeOK` must hold. A transaction has one commit or abort outcome, all keys
agree with the primary outcome, locks and writes are unique and coherent,
message timestamps are consistent, and both optimistic and pessimistic reads
obey snapshot isolation.

## Observable Interface

- Constants: `KEY, OPTIMISTIC_CLIENT, PESSIMISTIC_CLIENT, CLIENT_READ_KEY,
  CLIENT_WRITE_KEY, CLIENT_PRIMARY`
- Variables: `req_msgs, resp_msgs, key_data, key_lock, key_write,
  client_stage, client_ts, client_key, client_read, next_ts`
- Required operators: `Init, Next, Spec, TypeOK, UniqueCommitOrAbort,
  CommitConsistency, AbortConsistency, WriteConsistency, UniqueLockOrWrite,
  UniqueWrite, MsgTsConsistency, OptimisticReadSnapshotIsolation,
  PessimisticReadSnapshotIsolation`
- Required actions: `ClientReadOptimistic(c), ClientLockKey(c),
  ClientPrewriteOptimistic(c), ClientPrewritePessimistic(c), ClientCommit(c),
  ServerReadKey, ServerLockKey, ServerPrewriteOptimistic,
  ServerPrewritePessimistic, ServerCommit, ServerCheckTxnStatus,
  ServerResolveCommitted, ServerResolveRollbacked`

Names and parameter order are exact.

## Deliverables

Write an executable `Solution.tla` module implementing this protocol.

## Source record
- https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/DistributedTransaction/DistributedTransaction.tla
- https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/DistributedTransaction/README.md
