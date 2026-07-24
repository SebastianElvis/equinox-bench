# Natural-language formalization task

## Model

Model the externally visible behavior of a multi-view Microsoft CCF service.
Clients issue read-write and read-only requests; leaders append transactions
to view-specific ledger branches. Transactions are identified by view and
sequence number. Existing branches are immutable, but a view change creates a
new branch from a committed prefix.

## State

`history` is the ordered external trace of requests, responses, and committed
or invalid status replies. `ledgerBranches` is a sequence of append-only
branches whose entries carry a view and optionally a transaction. `action`
records the last transition. Initially history is empty and the first branch
set consists of empty ledgers.

## Communication

Read-write responses expose the branch prefix observed at execution and the
transaction ID assigned to the request. Read-only responses expose an observed
prefix without adding a transaction. Later status replies classify an earlier
read-write response's transaction ID as committed or invalid.

## Transitions

- Submit a fresh read-write or read-only request using a monotonically
  allocated request identifier.
- Execute a read-write request at most once by appending it to any current or
  former branch, then respond at most once with that branch's observed prefix.
- Respond to a read-only request from a branch prefix consistent with the
  service's committed external history.
- Report committed only when the highest-view branch contains the same
  view-tagged entry at that sequence and no incompatible invalid status has
  been recorded.
- Append unrelated ledger entries that affect sequence positions.
- On view change, choose a branch containing all committed entries, truncate
  only its uncommitted suffix, and append that prefix as a new branch.
- Report invalid when a response's entry was overwritten, bypassed by a higher
  committed view, or made impossible by a future view.

## Faults

Leader change may roll back transactions already returned to clients but not
yet committed. Committed prefixes cannot be corrupted. No Byzantine leader or
client is modeled.

## Fairness

`Spec` has no fairness.

## Properties

Expose `TypeOK`, history and ledger typing, append-only branch monotonicity,
and `AllCommittedObservedRoInv`: every committed observation returned by a
read-only request must be compatible with the committed observations already
visible in external history.

## Observable Interface

- Variables: `history, ledgerBranches, action`
- Required operators: `Init, Next, Spec, TypeOK, HistoryTypeOK, LedgerTypeOK,
  LedgersMonoProp, AllCommittedObservedRoInv`
- Required actions: `RwTxRequestAction, RwTxExecuteAction(i),
  RwTxResponseAction(i), StatusCommittedResponseAction(i),
  AppendOtherTxnAction, RoTxRequestAction, RoTxResponseAction(i),
  TruncateLedgerAction, StatusInvalidResponseAction(i)`

Names and parameter order are exact.

## Deliverables

Write an executable `Solution.tla` module implementing this state machine.

## Source record
- https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/Consistency.tla
- https://github.com/microsoft/CCF/tree/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency
