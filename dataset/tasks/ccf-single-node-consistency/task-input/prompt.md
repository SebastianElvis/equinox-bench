# Natural-language formalization task

## Model

Model a bounded single-node replicated transactional ledger service with no view changes. Client
read-write transactions execute against one append-only ledger. Bound the
external history length by `HistoryLimit`.

## State

`V1` is an ordered trace of read-write requests, responses, and committed
status replies. `V2` contains the single-node ledger branch.

`V2` is a sequence of ledger branches indexed by view. It has `FirstBranch`
branches, and each branch is initially an empty sequence. The position of a
ledger entry in its branch is its sequence number. Each ledger entry is a
record with fields `"view"` and `"tx"`. The `"view"` field holds the branch
view, and the `"tx"` field holds the transaction number.

`V1` is initially empty. Each event in `V1` is a record. Its `"type"` field holds the event-kind
constant.

- A request has the fields `"type"` and `"tx"`. The `"tx"` field holds the
  transaction number. The first request gets zero, and each later request gets
  the number of the last request plus one.
- A response has the fields `"type"`, `"tx"`, `"observed"`, and `"tx_id"`.
  The `"observed"` field holds the sequence of transaction numbers in the
  ledger prefix up to and including the executed entry. The `"tx_id"` field
  holds the pair of the entry view and its sequence number.
- A status reply has the fields `"type"`, `"tx_id"`, and `"status"`. The
  `"status"` field holds `CommittedStatus`.

## Communication

A request gets a fresh transaction number. Execution appends it once to the
ledger. A response reports the observed transaction prefix and transaction ID
formed from view and sequence number. A later status reply may report it
committed.

## Transitions

- `O2` submits a request only while history is below the
  bound.
- The execution action appends a requested transaction not already present.
- `O3` returns one response for an executed request within
  the history bound.
- `O5` reports commit only when the latest ledger
  contains the same view-tagged entry at that sequence and the history bound
  permits it.
- No rollback, truncation, or invalid status is possible in the single-node
  model.

## Faults

No view change, crash, rollback, or Byzantine behavior is modeled.

## Fairness

`O4` has no fairness.

## Properties

Expose history and ledger typing and append-only branch monotonicity. The main
finite configuration checks these properties:

- Every response follows its associated request.
- Each committed read-write response observes every earlier committed
  transaction.
- Responses observe only requested transactions and observe each request at
  most once.
- A transaction ID identifies one read-write transaction. Each transaction
  has one transaction ID. Each sequence number identifies one read-write
  transaction.
- Commit and invalid status replies remain consistent across views and
  sequence numbers.
- Every pair of read-write observations is prefix-comparable. This also holds
  when the comparison includes only committed transactions.
- An invalid transaction is not observed by another response. A committed
  response does not observe an invalid transaction.

The second finite configuration uses a reachability control. A violation of
that control confirms that a committed transaction is reachable.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `CommittedStatus`, `FirstBranch`, `HistoryLimit`, `InvalidStatus`, `RoTxRequest`, `RoTxResponse`, `RwTxRequest`, `RwTxResponse`, `TxStatusReceived`
- Variables: `V1`, `V2`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `O5`

## Deliverables

Write an executable `Solution.tla` module implementing this bounded service.
