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

Expose exactly these required names and signatures.

- Constants: `CLIENT_PRIMARY`, `CLIENT_READ_KEY`, `CLIENT_WRITE_KEY`, `KEY`, `OPTIMISTIC_CLIENT`, `PESSIMISTIC_CLIENT`
- Variables: `client_key`, `client_read`, `client_stage`, `client_ts`, `key_data`, `key_lock`, `key_write`, `next_ts`, `req_msgs`, `resp_msgs`
- Actions: `ClientCommit(c)`, `ClientLockKey(c)`, `ClientLockKeyFailedWriteConflict(resp)`, `ClientLockKeySucceed(resp)`, `ClientPrewriteOptimistic(c)`, `ClientPrewritePessimistic(c)`, `ClientPrewrited(resp)`, `ClientReadOptimistic(c)`, `ClientReadOptimisticSucceed(resp)`, `ClientResolveLock(resp)`, `ClientRetryCommit(resp)`, `MsgTsConsistency`, `ServerCheckTxnStatus`, `ServerCommit`, `ServerLockKey`, `ServerPrewriteOptimistic`, `ServerPrewritePessimistic`, `ServerReadKey`, `ServerResolveCommitted`, `ServerResolveRollbacked`, `commit(pk, start_ts, commit_ts)`, `keyCommitted(k, start_ts)`, `unlock_key(k)`
- Operators: `AbortConsistency`, `CLIENT`, `CLIENT_KEY`, `CommitConsistency`, `DirectRespMessages`, `Init`, `Next`, `NoneTs`, `OptimisticReadSnapshotIsolation`, `PessimisticReadSnapshotIsolation`, `ReqMessages`, `RespMessages`, `SendReq(msg)`, `SendReqs(msgs)`, `SendResp(msg)`, `SendResps(msgs)`, `Spec`, `Ts`, `TypeOK`, `UniqueCommitOrAbort`, `UniqueLockOrWrite`, `UniqueWrite`, `ValueTs`, `WriteConsistency`, `add_client_read_history(c, k, value_ts)`, `check_txn_status_has_lock(lock, caller_start_ts, resolving_pessimistic_lock)`, `check_txn_status_missing_lock(start_ts, pk, resolving_pessimistic_lock)`, `client_vars`, `find_readable_commit(k, read_ts)`, `key_vars`, `msg_vars`, `respond_lock_key_succeed(k, start_ts, for_update_ts)`, `respond_read_succeed(k, start_ts)`, `rollback(k, start_ts)`

## Deliverables

Write an executable `Solution.tla` module implementing this protocol.
