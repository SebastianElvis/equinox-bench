# Natural-language formalization task

## Model

Model the externally visible transaction consistency of a bounded multi-node
replicated transactional ledger service. Transaction values and views are finite. `HistoryLimit`
bounds the length of the history. `ViewLimit` bounds the number of ledger
branches.
Each view has an append-only ledger branch; a leader change may create a new
branch from a committed prefix.

## State

`V1` is the ordered external trace of read-write requests, responses, and
transaction-status replies. `V2` is the sequence of ledger
branches, each containing entries tagged by view and a transaction.
Initially `V1` is empty, and `V2` holds exactly `FirstBranch` empty branches.

Each ledger entry is a record with fields `"view"` and `"tx"`. No step
appends an entry without a transaction, so every entry in `V2` has both
fields. The `"view"` field holds the index of the branch that first appended
the entry. A truncation copies entries with their `"view"` values unchanged.
The `"tx"` field holds the transaction value. The position of an entry in its
branch is its sequence number.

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

In this section, the commit point is the highest sequence number among the
transaction IDs that have a committed status reply in `V1`. The commit point
is 0 when `V1` has no committed status reply. The last branch is the branch
with the highest index in `V2`.

- A request step appends a request with the next transaction value to `V1`.
  It is enabled only while the length of `V1` is less than `HistoryLimit`.
  A new request does not need an earlier request to be executed.
- An execute step selects a request in `V1` whose transaction value occurs in
  no entry of any branch in `V2`. It appends an entry with that transaction
  to one branch whose index is at least `FirstBranch`. The `"view"` field of
  the new entry is the index of that branch. This step has no history limit,
  and it does not change `V1`.
- A response step selects a request in `V1` that has no later response with
  the same transaction value. It selects one branch whose index is at least
  `FirstBranch` and one entry in that branch with that transaction value. It
  appends a response for that entry to `V1`. It is enabled only while the
  length of `V1` is less than `HistoryLimit`.
- A committed-status step selects a response in `V1` with ID `(v, s)`. It is
  enabled only when the last branch has at least `s` entries and the entry at
  position `s` of the last branch has view `v`. It is blocked exactly by an
  earlier invalid status reply in `V1` with view `v` and a sequence number
  at most `s`. It is enabled only while the length of `V1` is less than
  `HistoryLimit`. It appends a committed status reply with ID `(v, s)`. The
  same committed status reply may be appended again.
- A truncation step models leader election. It is enabled only while the
  number of branches in `V2` is less than `ViewLimit`. It chooses any branch
  in `V2` whose length is at least the commit point. When the commit point is
  not 0, the entry of that branch at the commit point must have view `w` such
  that `(w, commit point)` has a committed status reply in `V1`. The step
  chooses a length `n` from the commit point to the length of that branch. It
  appends the first `n` entries of that branch to `V2` as a new branch.
  Existing branches remain unchanged. This step does not change `V1` and has
  no history limit.
- An invalid-status step selects a response in `V1` with ID `(v, s)`. It
  appends an invalid status reply with ID `(v, s)` when one of these three
  conditions holds:
  - The commit point is at least `s`, the last branch has at least `s`
    entries, and the entry at position `s` of the last branch has a view
    other than `v`.
  - The commit point is greater than 0 and less than `s`, and the entry at the
    commit point of the last branch has a view greater than `v`.
  - `v` equals the number of branches in `V2`, and `s` is greater than the
    commit point.
- The invalid-status step is enabled only while the length of `V1` is less
  than `HistoryLimit`. The same invalid status reply may be appended again.
- Every step changes either `V1` or `V2`, and leaves the other variable
  unchanged.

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
