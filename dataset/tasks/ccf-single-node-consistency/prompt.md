# Natural-language formalization task

## Model

Model a bounded single-node Microsoft CCF service with no view changes. Client
read-write transactions execute against one append-only ledger. Bound the
external history length by `HistoryLimit`.

## State

`history` is an ordered trace of read-write requests, responses, and committed
status replies. `ledgerBranches` contains the single-node ledger branch. It
begins empty.

## Communication

A request gets a fresh transaction number. Execution appends it once to the
ledger. A response reports the observed transaction prefix and transaction ID
formed from view and sequence number. A later status reply may report it
committed.

## Transitions

- `MCRwTxRequestAction` submits a request only while history is below the
  bound.
- `RwTxExecuteAction` appends a requested transaction not already present.
- `MCRwTxResponseAction` returns one response for an executed request within
  the history bound.
- `MCStatusCommittedResponseAction` reports commit only when the latest ledger
  contains the same view-tagged entry at that sequence and the history bound
  permits it.
- No rollback, truncation, or invalid status is possible in the single-node
  model.

## Faults

No view change, crash, rollback, or Byzantine behavior is modeled.

## Fairness

`MCSpecSingleNode` has no fairness.

## Properties

Expose history and ledger typing and append-only branch monotonicity. The main
finite configuration checks the exact operators
`AllReceivedIsFirstSentInv`, `AllCommittedObservedInv`,
`OnlyObserveSentRequestsInv`, `UniqueTxsInv`, `UniqueTxIdsInv`,
`UniqueSeqNumsInv`, `CommittedOrInvalidStrongInv`, `RwSerializableInv`,
`CommittedRwSerializableInv`, `InvalidNotObservedInv`,
`InvalidNotObservedByCommittedInv`, and `AtMostOnceObservedInv`.

The second finite configuration checks `SomeCommittedTxDebugInv` to confirm
that a committed transaction is reachable.

## Observable Interface

- Constants: `RwTxRequest, RwTxResponse, RoTxRequest, RoTxResponse,
  TxStatusReceived, CommittedStatus, InvalidStatus, FirstBranch, HistoryLimit`
- Variables: `history, ledgerBranches`
- Required operators: `vars, Init, TypeOK, LedgerTypeOK, LedgersMonoProp,
  MCNextSingleNodeAction, MCSpecSingleNode, AllReceivedIsFirstSentInv,
  AllCommittedObservedInv, OnlyObserveSentRequestsInv, UniqueTxsInv,
  UniqueTxIdsInv, UniqueSeqNumsInv, CommittedOrInvalidStrongInv,
  RwSerializableInv, CommittedRwSerializableInv, InvalidNotObservedInv,
  InvalidNotObservedByCommittedInv, AtMostOnceObservedInv,
  SomeCommittedTxDebugInv`
- Required actions: `MCRwTxRequestAction, RwTxExecuteAction,
  MCRwTxResponseAction, MCStatusCommittedResponseAction`

Names are exact.

## Deliverables

Write an executable `Solution.tla` module implementing this bounded service.

## Source record
- https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MCSingleNode.tla
- https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/SingleNode.tla
- https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MCSingleNode.cfg
- https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MCSingleNodeCommitReachability.cfg
