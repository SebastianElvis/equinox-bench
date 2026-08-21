# Natural-language formalization task

## Model

Model the externally visible transaction consistency of a bounded multi-node
Microsoft CCF service. Transaction values and views are finite. Bound history
length and the number of view changes with `HistoryLimit` and `ViewLimit`.
Each view has an append-only ledger branch; a leader change may create a new
branch from a committed prefix.

## State

`V1` is the ordered external trace of read-write requests, responses, and
transaction-status replies. `V2` is the sequence of ledger
branches, each containing entries tagged by view and optionally a transaction.
The first `FirstBranch` branches begin empty.

## Communication

A request receives a monotonically assigned transaction identifier. Execution
may append it to any current or former leader branch. A response reports the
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

Write an executable `Solution.tla` module implementing this state machine.
