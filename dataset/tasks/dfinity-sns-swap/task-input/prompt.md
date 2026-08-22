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
- `A13(self)` queries that escrow balance and updates the
  buyer's accepted amount only after a successful response.
- Independent actions move the open swap to COMMITTED or ABORTED.
- `A5(self)` snapshots remaining buyers. On commit it sweeps ICP to
  governance, constructs neuron recipes, and distributes SNS balances; on
  abort it does not perform committed distribution. Repeated and concurrent
  finalization must be idempotent.
- `A16(self)` returns an aborted buyer's remaining escrowed ICP,
  correctly handling success and error replies.
- ICP and SNS ledger loops apply valid transfers atomically; error loops
  nondeterministically reject calls.

The candidate `Init` must admit the same initial states as the source `Init`;
the candidate `Next` must implement the source `Next` transition relation.

## Faults

Ledger calls can fail or be delayed. Finalize, refresh, and refund calls may
overlap and be retried. There are no Byzantine ledgers or process crashes.

## Fairness

Expose the source `O7` and `O28`. Under fair service,
committed ICP sweeps and aborted refunds eventually settle. `Spec` remains the
unfair safety behavior.

## Properties

While open, buyer accounting must match escrow balances and total ICP must be
conserved except for modeled transfers. Spontaneous ledger errors may break
progress but not safety. Expose the separate committed-sweep and aborted-refund
liveness properties.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `ABORTED`, `COMMITTED`, `GOVERNANCE_PRINCIPAL`, `INITIAL_PER_USER_BALANCE`, `MAX_REFUND_AMOUNT`, `OPEN`, `PIDS_FINALIZE`, `PIDS_REFRESH_BUYER_TOKEN`, `PIDS_REFUND_ICP`, `PID_ABORT`, `PID_COMMIT`, `PID_ICP_LEDGER`, `PID_ICP_LEDGER_ERROR`, `PID_ICP_USER_TRANSFER`, `PID_SNS_LEDGER`, `PID_SNS_LEDGER_ERROR`, `SWAP_PRINCIPAL`, `USERS`, `defaultInitValue`
- Variables: `V1`, `V10`, `V11`, `V12`, `V13`, `V14`, `V15`, `V16`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1`, `A10(self)`, `A11`, `A12(self)`, `A13(self)`, `A14(self)`, `A15(self)`, `A16(self)`, `A17(self)`, `A18`, `A19`, `A2`, `A20(self)`, `A21(self)`, `A3(self)`, `A4(self)`, `A5(self)`, `A6(self)`, `A7`, `A8`, `A9(self)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14`, `O15`, `O16`, `O17`, `O18`, `O19(msg)`, `O2(pid, account)`, `O20(response)`, `O21(response)`, `O22(msg)`, `O23`, `O24(pid, result)`, `O25`, `O26`, `O27`, `O28`, `O29(S)`, `O3(msg)`, `O30(ledger, from, to, amount)`, `O31(pid, from, to, amount)`, `O4`, `O5(pid)`, `O6(user)`, `O7`, `O8`, `O9`, `Spec`

## Deliverables

Write an executable `Solution.tla` module implementing this state machine.
