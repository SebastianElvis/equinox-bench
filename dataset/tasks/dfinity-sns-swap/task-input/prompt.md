# Natural-language formalization task

## Model

Model an SNS token sale coordinating users, an ICP ledger, an SNS ledger, and
governance. A finite user set and process-id sets bound concurrent refresh,
finalize, and refund calls. The lifecycle is OPEN, COMMITTED, or ABORTED.

## State

`V5` is the lifecycle. `V2` maps buyers to accepted ICP amounts and two
transfer flags. `V6` holds neuron recipes. `V3` and `V13` hold ICP and SNS
balances. `V15` and `V16` are FIFO request channels to the ledgers. `V4` and
`V14` are unordered response sets. `V9` holds process locations. `V1`, `V7`,
`V8`, `V10`, `V11`, and `V12` hold the account, next buyer, next investor,
refund arguments, remaining buyers, and remaining investors.

Initially the swap is open. The buyer function and neuron-recipe sequence are
empty. Each user has `INITIAL_PER_USER_BALANCE` ICP. Each escrow account and
the governance account have zero ICP. Each user has zero SNS. All channels are
empty. Each local value is empty or `defaultInitValue` as its type requires.

## Communication

Refresh queries the ICP ledger. Refund and finalization request ICP transfers.
Committed finalization sweeps buyer ICP to governance and distributes SNS
tokens through the SNS ledger. Each process permits at most one outstanding
call and blocks for its matching response. Dedicated environment loops may
inject ledger errors.

## Transitions

- `A11` lets a user transfer any permitted ICP amount to its escrow account.
- `A13(self)` combines `A14(self)`, which requests an escrow balance, and
  `A12(self)`, which consumes the matching response. A successful response can
  leave the buyer record unchanged or increase its accepted amount by any
  positive value that does not exceed the new escrow balance.
- `A2` commits an open swap and copies `V2` to `V6`. `A1` aborts an open swap.
- `A5(self)` combines `A6`, `A9`, `A10`, `A3`, `A20`, `A21`, and `A4` for one
  finalizer. These actions snapshot and scan buyers, process ICP responses,
  then scan recipes and process SNS responses on commit. On abort, the ICP
  sweep sends accepted amounts back to buyers and skips the SNS sweep.
- `A16(self)` combines `A17(self)` and `A15(self)`. It may request an ICP
  refund after either commit or abort. It consumes a matching response without
  inspecting its status and then clears the local arguments.
- `A7` and `A18` process one ICP or SNS request. `A8` and `A19` instead consume
  one request and return an error.

The candidate `Init` must admit the same initial states as the source `Init`;
the candidate `Next` must implement the source `Next` transition relation.

## Faults

Ledger calls can fail or be delayed. Finalize, refresh, and refund calls may
overlap and be retried. There are no Byzantine ledgers or process crashes.

## Fairness

`O7` requires weak fairness for both successful ledger loops, commit, abort,
and every finalizer. It also forbids spontaneous ledger-only errors from
occurring infinitely often. `O28` adds `O7` to `Spec`. `Spec` remains the
unfair safety behavior.

## Properties

`O13` requires each accepted buyer amount not to exceed that buyer's escrow
balance while the swap is open. `O10` requires committed ICP and SNS balances
to reach the recorded buyer amounts. It also forbids SNS distribution after
abort. `O11` assumes user transfers eventually stop and suitable refund calls
continue. It then requires each user's combined ICP and SNS value to equal its
initial ICP value, and requires full ICP recovery after abort.

`O14` through `O18` are diagnostic predicates for zero buyer amounts, zero
governance balance, no abort, no commit, and no buyers. `O23` is the
no-infinite-spontaneous-errors condition used by `O7`. `O25` is the union of
all singleton and set process ids. `O8`, `O9`, `O12`, `O26`, and `O27` are
the five environment loop actions described above.

`O2` constructs a balance query. `O31` constructs a transfer request. `O5`
and `O24` construct error and success responses. `O3(msg)` returns its caller.
`O19`, `O20`, `O21`, and `O22` test the query, error, success, and transfer
kinds. `O6(user)` is `<<SWAP_PRINCIPAL, user>>`. `O30` moves an amount between
two entries of a ledger function. `O29(S)` sums ICP balances over `S`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `ABORTED`, `COMMITTED`, `GOVERNANCE_PRINCIPAL`, `INITIAL_PER_USER_BALANCE`, `MAX_REFUND_AMOUNT`, `OPEN`, `PIDS_FINALIZE`, `PIDS_REFRESH_BUYER_TOKEN`, `PIDS_REFUND_ICP`, `PID_ABORT`, `PID_COMMIT`, `PID_ICP_LEDGER`, `PID_ICP_LEDGER_ERROR`, `PID_ICP_USER_TRANSFER`, `PID_SNS_LEDGER`, `PID_SNS_LEDGER_ERROR`, `SWAP_PRINCIPAL`, `USERS`, `defaultInitValue`
- Variables: `V1`, `V10`, `V11`, `V12`, `V13`, `V14`, `V15`, `V16`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1`, `A10(self)`, `A11`, `A12(self)`, `A13(self)`, `A14(self)`, `A15(self)`, `A16(self)`, `A17(self)`, `A18`, `A19`, `A2`, `A20(self)`, `A21(self)`, `A3(self)`, `A4(self)`, `A5(self)`, `A6(self)`, `A7`, `A8`, `A9(self)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14`, `O15`, `O16`, `O17`, `O18`, `O19(msg)`, `O2(pid, account)`, `O20(response)`, `O21(response)`, `O22(msg)`, `O23`, `O24(pid, result)`, `O25`, `O26`, `O27`, `O28`, `O29(S)`, `O3(msg)`, `O30(ledger, from, to, amount)`, `O31(pid, from, to, amount)`, `O4`, `O5(pid)`, `O6(user)`, `O7`, `O8`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
