# Natural-language formalization task

## Model

Model the externally visible transaction consistency of a bounded multi-node
replicated transactional ledger service. Transaction values and views are finite. Bound history
length and the number of view changes with `HistoryLimit` and `ViewLimit`.
Each view has an append-only ledger branch; a leader change may create a new
branch from a committed prefix.

## State

`V1` is the ordered external trace of read-write requests, responses, and
transaction-status replies. `V2` is the sequence of ledger
branches, each containing entries tagged by view and optionally a transaction.
The first `FirstBranch` branches begin empty.

Each ledger entry is a record. A transaction entry has fields `"view"` and
`"tx"`. An unrelated entry has only the field `"view"`. The `"view"` field
holds the index of the branch that appended the entry. The `"tx"` field holds
the transaction value. The position of an entry in its branch is its sequence
number.

Each event in `V1` is a record, and its `"type"` field holds the event kind:

- A request has fields `"type"` (equal to `RwTxRequest`) and `"tx"` (the
  transaction value).
- A response has fields `"type"` (equal to `RwTxResponse`), `"tx"` (the
  transaction value), `"observed"`, and `"tx_id"`. The `"observed"` field is
  the sequence of transaction values in the transaction entries of the branch
  prefix that ends at the executed entry. The `"tx_id"` field is the pair of
  the entry's `"view"` value and its sequence number.
- A status reply has fields `"type"` (equal to `TxStatusReceived`),
  `"tx_id"` (the transaction ID of the response), and `"status"` (equal to
  `CommittedStatus` or `InvalidStatus`).

The first request carries transaction value 0. Each later request carries the
transaction value of the last request plus one.

## Communication

A request receives the next transaction value. Execution may append it to any
current or former leader branch. A response reports the
prefix observed at execution and the transaction ID `(view, sequence number)`.
Later status replies report that ID committed or invalid.

## Transitions

- Submit, execute, and respond to one read-write request, without executing or
  responding to the same request twice.
- Append unrelated ledger entries that affect sequence numbers but not the
  modeled application history.
- A committed-status reply is allowed only if the highest-view branch contains
  the same view-tagged transaction at that sequence number and no incompatible
  invalidation has already been recorded.
- A truncation action models leader election. It chooses a branch containing
  every committed entry. It retains a prefix no shorter than the commit
  sequence and appends it as a new view. Existing branches remain immutable.
- An invalid-status response action may invalidate a response whose
  transaction has been overwritten at its sequence, bypassed by a higher
  committed view, or belongs to a future position already ruled out.
- The bounded checker actions additionally enforce history and view limits.

The candidate `Init` must admit the same initial states as the source `Init`.
The candidate `Next` must implement the same transition relation as the
source checker action `O1`.

## Faults

Leaders may change after exposing uncommitted transactions, rolling them back
or replacing their sequence positions. The model excludes Byzantine leaders
and corruption of committed prefixes.

## Fairness

`O2` imposes no fairness.

## Properties

Expose ledger and history typing, monotonicity of every existing branch, and
the imported external-history invariants: committed transaction IDs never
become invalid, invalid IDs never become committed, committed observations
form compatible prefixes, and view changes retain every committed entry.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `CommittedStatus`, `FirstBranch`, `HistoryLimit`, `InvalidStatus`, `RoTxRequest`, `RoTxResponse`, `RwTxRequest`, `RwTxResponse`, `TxStatusReceived`, `ViewLimit`
- Variables: `V1`, `V2`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
