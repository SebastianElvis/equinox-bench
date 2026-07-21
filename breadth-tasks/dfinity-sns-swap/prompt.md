# Natural-language formalization task

## Model

Model an SNS token sale coordinating users, an ICP ledger, an SNS ledger, and
governance. A finite user set and process-id sets bound concurrent refresh,
finalize, and refund calls. The lifecycle is OPEN, COMMITTED, or ABORTED.

## State

Record lifecycle, per-user accepted ICP contributions, generated neuron
recipes, ICP and SNS balances, four asynchronous request/response channels,
process locations, and local state for accounts, remaining buyers/investors,
and refund arguments.

Initially the swap is open, no buyer is recorded, no neuron recipe exists,
every user has the configured ICP balance, special principals have their
initial balances, and all channels are empty.

## Communication

Refresh and refund query or transfer ICP through the ICP ledger. Finalization
sweeps buyer ICP to governance and distributes SNS tokens through the SNS
ledger. Each process permits at most one outstanding call and blocks for its
matching response. Dedicated environment loops may inject ledger errors.

## Transitions

- A user may transfer ICP to its swap escrow account.
- `Refresh_Buyer_Token(self)` queries that escrow balance and updates the
  buyer's accepted amount only after a successful response.
- Independent actions move the open swap to COMMITTED or ABORTED.
- `Finalize(self)` snapshots remaining buyers. On commit it sweeps ICP to
  governance, constructs neuron recipes, and distributes SNS balances; on
  abort it does not perform committed distribution. Repeated and concurrent
  finalization must be idempotent.
- `Refund_Icp(self)` returns an aborted buyer's remaining escrowed ICP,
  correctly handling success and error replies.
- ICP and SNS ledger loops apply valid transfers atomically; error loops
  nondeterministically reject calls.

The candidate `Init` must admit the same initial states as the source `Init`;
the candidate `Next` must implement the source `Next` transition relation.

## Faults

Ledger calls can fail or be delayed. Finalize, refresh, and refund calls may
overlap and be retried. There are no Byzantine ledgers or process crashes.

## Fairness

Expose the source `Fairness` and `Spec_Liveness`. Under fair service,
committed ICP sweeps and aborted refunds eventually settle. `Spec` remains the
unfair safety behavior.

## Properties

While open, buyer accounting must match escrow balances and total ICP must be
conserved except for modeled transfers. Spontaneous ledger errors may break
progress but not safety. Expose the separate committed-sweep and aborted-refund
liveness properties.

## Observable Interface

- Constants: `USERS, MAX_REFUND_AMOUNT, INITIAL_PER_USER_BALANCE, OPEN,
  ABORTED, COMMITTED, SWAP_PRINCIPAL, GOVERNANCE_PRINCIPAL,
  PIDS_REFRESH_BUYER_TOKEN, PIDS_FINALIZE, PIDS_REFUND_ICP,
  PID_ICP_USER_TRANSFER, PID_ICP_LEDGER_ERROR, PID_ICP_LEDGER,
  PID_SNS_LEDGER, PID_SNS_LEDGER_ERROR, PID_COMMIT, PID_ABORT,
  defaultInitValue`
- Variables: `lifecycle, buyers, neuron_recipes, icp_balances, sns_balances,
  swap_to_icp_ledger, icp_ledger_to_swap, swap_to_sns_ledger,
  sns_ledger_to_swap, pc, account, remaining_buyers, next_buyer,
  remaining_investors, next_investor, refund_args`
- Required operators: `Init, Next, Spec, Fairness, Spec_Liveness,
  Inv_Open_Amount, ICP_Liveness_Commit, ICP_Liveness_Refund`
- Required actions: `ICP_User_Transfer, ICP_Ledger_Error, ICP_Ledger,
  SNS_Ledger, SNS_Ledger_Error, Commit, Abort, Refresh_Buyer_Token(self),
  Finalize(self), Refund_Icp(self)`

Names and parameter order are exact.
The candidate semantic entry points are `Init`, `Next`.

## Deliverables

Write an executable `Solution.tla` module implementing this state machine.

## Provenance

- https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/sns-swap/Swap.tla
- https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/README.md
