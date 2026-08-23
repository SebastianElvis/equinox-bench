# Natural-language formalization task

## Model

Model a bounded single-node Microsoft CCF service with no view changes. Client
read-write transactions execute against one append-only ledger. Bound the
external history length by `HistoryLimit`.

## State

`V1` is an ordered trace of read-write requests, responses, and committed
status replies. `V2` contains the single-node ledger branch. It
begins empty.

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
