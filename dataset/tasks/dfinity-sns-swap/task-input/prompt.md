# Natural-language formalization task

## Model

Model a token sale for a new decentralized organization. The sale coordinates
users, a payment-token ledger, a sale-token ledger, and a governance account.
A finite user set and process-id sets bound concurrent refresh, finalize, and
refund calls. The lifecycle is `OPEN`, `COMMITTED`, or `ABORTED`.

The payment-token ledger runs as process `PID_ICP_LEDGER`, and process
`PID_ICP_LEDGER_ERROR` injects its errors. The sale-token ledger runs as
process `PID_SNS_LEDGER`, and process `PID_SNS_LEDGER_ERROR` injects its
errors.

## State

`V5` is the lifecycle. `V2` maps buyers to accepted payment-token amounts and
two transfer flags. `V6` holds neuron recipes. `V3` and `V13` hold
payment-token and sale-token balances. `V15` and `V16` are FIFO request
channels to the payment-token and sale-token ledgers. `V4` and `V14` are
unordered response sets from these two ledgers. `V9` holds process locations.
`V1`, `V7`, `V8`, `V10`, `V11`, and `V12` hold the account, next buyer, next
investor, refund arguments, remaining buyers, and remaining investors.

Each value of `V2` and of `V6` is a record with exactly the fields
`"amount"`, `"transfer_started"`, and `"transfer_succeeded"`. The `"amount"`
field holds the accepted payment-token amount of the buyer. In `V2`,
the flags track the payment-token sweep transfer of the buyer. In `V6`, the
flags track the sale-token transfer of the investor. The `"transfer_started"`
field is `TRUE` when a finalizer has sent the transfer and no failure response
has reset it. The `"transfer_succeeded"` field is `TRUE` when the transfer
received a success response. A refresh that increases an amount sets both
flags to `FALSE`.

`V9` maps each process id to one of these control labels:

- `"ICP_User_Transfer_Loop"`, `"ICP_Ledger_Loop"`, `"ICP_Ledger_Error_Loop"`,
  `"SNS_Ledger_Loop"`, and `"SNS_Ledger_Error_Loop"`: the permanent labels of
  the user-transfer process and the four ledger loops. These labels belong to
  `A11`, `A7`, `A8`, `A18`, and `A19`, in that order.
- `"Commit_"` and `"Abort_"`: the commit and abort processes have not yet run
  `A2` or `A1`. After the step, each of these processes is at `"Done"`.
- `"Refresh_Loop"`: a refresh process may start a call with `A14(self)`.
  `"Refresh_Await_Ledger_Answer"`: it waits for the balance response in
  `A12(self)`.
- `"Finalize_Swap_Loop"`: a finalizer may start a call with `A6(self)`.
  `"ICP_Sweep_Loop"`: it scans the next buyer in `A9(self)`.
  `"ICP_Sweep_Receive_Answer"`: it waits for the payment-token transfer
  response in `A10(self)`. `"End_ICP_Sweep_Loop"`: it ends the buyer scan in
  `A3(self)`. `"SNS_Sweep_Loop"`: it scans the next recipe in `A20(self)`.
  `"SNS_Sweep_Receive_Answer"`: it waits for the sale-token transfer response
  in `A21(self)`. `"End_SNS_Sweep_Loop"`: it ends the recipe scan in
  `A4(self)`.
- `"Refund_Icp_Loop"`: a refund process may start a call with `A17(self)`.
  `"Refund_Await_Response"`: it waits for the refund response in `A15(self)`.

Initially the swap is open. The buyer function and neuron-recipe sequence are
empty. Each user has `INITIAL_PER_USER_BALANCE` payment tokens. Each escrow
account and the governance account have zero payment tokens. Each user has
zero sale tokens. All channels are empty. Each local value is empty or
`defaultInitValue` as its type requires.

## Communication

Refresh queries the payment-token ledger. Refund and finalization request
payment-token transfers. Committed finalization sweeps buyer payment tokens to
governance and distributes sale tokens through the sale-token ledger. Each
process permits at most one outstanding call and blocks for its matching
response. Dedicated environment loops may inject ledger errors.

Each request in `V15` or `V16` is a record with a `"caller"` field and a
`"type"` field. The `"caller"` field holds the process id of the sender.

- A balance query has exactly the fields `"caller"`, `"type"`, and
  `"account"`. Its `"type"` is `"acc_bal"`. The `"account"` field holds the
  queried account.
- A transfer request has exactly the fields `"caller"`, `"type"`, `"from"`,
  `"to"`, and `"amount"`. Its `"type"` is `"xfer"`. The `"from"` and `"to"`
  fields hold the source and destination accounts, and the `"amount"` field
  holds the amount. A sale-token transfer has `"from"` equal to
  `defaultInitValue`.

Only `V15` carries balance queries. Each response in `V4` or `V14` is a record
with a `"caller"` field and a `"status"` field. The `"caller"` field holds the
process id of the request sender.

- An error response has exactly the fields `"caller"` and `"status"`. Its
  `"status"` is `"Err"`.
- A success response has exactly the fields `"caller"`, `"status"`, and
  `"result"`. Its `"status"` is `"Ok"`. For a balance query, the `"result"`
  field holds the queried balance. For a transfer, the `"result"` field holds
  the empty set.

## Transitions

- `A11` lets a user transfer any permitted payment-token amount to its escrow
  account.
- `A13(self)` combines `A14(self)`, which requests an escrow balance, and
  `A12(self)`, which consumes the matching response. A successful response can
  leave the buyer record unchanged or increase its accepted amount by any
  positive value that does not exceed the new escrow balance.
- `A2` commits an open swap and copies `V2` to `V6`. `A1` aborts an open swap.
- `A5(self)` combines `A6`, `A9`, `A10`, `A3`, `A20`, `A21`, and `A4` for one
  finalizer. These actions snapshot and scan buyers, process payment-token
  responses, then scan recipes and process sale-token responses on commit. On
  abort, the payment-token sweep sends accepted amounts back to buyers and
  skips the sale-token sweep.
- `A16(self)` combines `A17(self)` and `A15(self)`. It may request a
  payment-token refund after either commit or abort. It consumes a matching
  response without inspecting its status and then clears the local arguments.
- `A7` and `A18` process one payment-token or sale-token request. `A8` and
  `A19` instead consume one request and return an error.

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
balance while the swap is open. `O10` requires committed payment-token and
sale-token balances to reach the recorded buyer amounts. It also forbids
sale-token distribution after abort. `O11` assumes user transfers eventually
stop and suitable refund calls continue. It then requires each user's combined
payment-token and sale-token value to equal its initial payment-token value,
and requires full payment-token recovery after abort.

`O14` through `O18` are diagnostic predicates for zero buyer amounts, zero
governance balance, no abort, no commit, and no buyers. `O23` is the
no-infinite-spontaneous-errors condition used by `O7`. `O25` is the union of
all singleton and set process ids. `O8`, `O9`, `O12`, `O26`, and `O27` are
the five environment loop actions described above.

`O2` constructs a balance query. `O31` constructs a transfer request. `O5`
and `O24` construct error and success responses. `O3(msg)` returns its caller.
`O19`, `O20`, `O21`, and `O22` test the query, error, success, and transfer
kinds. `O6(user)` is `<<SWAP_PRINCIPAL, user>>`. `O30` moves an amount between
two entries of a ledger function. `O29(S)` sums payment-token balances over `S`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `ABORTED`, `COMMITTED`, `GOVERNANCE_PRINCIPAL`, `INITIAL_PER_USER_BALANCE`, `MAX_REFUND_AMOUNT`, `OPEN`, `PIDS_FINALIZE`, `PIDS_REFRESH_BUYER_TOKEN`, `PIDS_REFUND_ICP`, `PID_ABORT`, `PID_COMMIT`, `PID_ICP_LEDGER`, `PID_ICP_LEDGER_ERROR`, `PID_ICP_USER_TRANSFER`, `PID_SNS_LEDGER`, `PID_SNS_LEDGER_ERROR`, `SWAP_PRINCIPAL`, `USERS`, `defaultInitValue`
- Variables: `V1`, `V10`, `V11`, `V12`, `V13`, `V14`, `V15`, `V16`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1`, `A10(self)`, `A11`, `A12(self)`, `A13(self)`, `A14(self)`, `A15(self)`, `A16(self)`, `A17(self)`, `A18`, `A19`, `A2`, `A20(self)`, `A21(self)`, `A3(self)`, `A4(self)`, `A5(self)`, `A6(self)`, `A7`, `A8`, `A9(self)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14`, `O15`, `O16`, `O17`, `O18`, `O19(msg)`, `O2(pid, account)`, `O20(response)`, `O21(response)`, `O22(msg)`, `O23`, `O24(pid, result)`, `O25`, `O26`, `O27`, `O28`, `O29(S)`, `O3(msg)`, `O30(ledger, from, to, amount)`, `O31(pid, from, to, amount)`, `O4`, `O5(pid)`, `O6(user)`, `O7`, `O8`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
