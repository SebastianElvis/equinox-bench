# Natural-language formalization task

## Model

Model the Internet Computer ckBTC minter coordinating a Bitcoin UTXO network,
a BTC canister, and a ckBTC ledger. Finite principals, subaccounts, update
balance calls, retrieval calls, and Bitcoin transfers bound concurrency and
state. Bitcoin-to-withdrawal-address conversion is supplied as a constant.

## State

Record Bitcoin UTXOs, the BTC canister's view, per-address UTXO-query state,
available and finalized UTXOs, locked UTXOs, pending withdrawals, submitted
Bitcoin transactions, ckBTC balances, and all request/response channels.
Track request identifiers, resubmission counts, process locations, and local
state for update-balance, retrieval, and heartbeat processes.

Initially Bitcoin supply is split between the user address and the minter
change address, ckBTC supply and message channels are empty, and no UTXO is
locked, available, finalized, pending, or submitted.

## Communication

The minter asks the BTC canister for UTXOs and submits Bitcoin transactions.
It asks the ckBTC ledger to mint after discovering new deposits and to burn
before queueing a withdrawal. Responses may report ordinary or system errors.
Every asynchronous call retains its caller identity.

## Transitions

- The Bitcoin environment performs bounded user transfers and confirms
  submitted minter transactions.
- The BTC canister serves UTXO queries and transaction submissions.
- `Update_Balance` queries one ckBTC deposit address, excludes already
  available, finalized, or locked UTXOs, and mints exactly the value of newly
  accepted UTXOs before marking them available.
- `Retrieve_BTC` burns ckBTC from the caller's withdrawal account, queues the
  requested Bitcoin amount, and leaves no withdrawal pending if the burn
  fails.
- Heartbeat selects available UTXOs to cover queued requests plus fee/change,
  locks inputs, submits a Bitcoin transaction, concludes confirmed
  submissions, finalizes fulfilled requests, records change UTXOs, and may
  resubmit recoverable transactions.
- Ledger and canister loops process their respective messages independently.

## Faults

Inter-canister responses may fail or be delayed. Submission may require
resubmission, but UTXOs cannot be spent twice and an external caller cannot
mint directly. The abstraction excludes Bitcoin reorganization probability
and cryptographic failure.

## Fairness

Expose `Fairness_Condition` and `Liveness_Spec`; liveness assumes the relevant
environment and service loops continue to run. Keep the safety `Spec`
separate.

## Properties

No ckBTC may exist without backing Bitcoin; available UTXOs must exist on the
Bitcoin network; completed work leaves no locks; total Bitcoin supply stays
constant; and UTXO identifiers are unique. Temporal properties require that
eligible Bitcoin is not left behind and constrain external transfers or
retrievals involving the minter change address.

## Observable Interface

- Constants: `PRINCIPALS, SUBACCOUNTS, MINTER_PRINCIPAL, MINTER_SUBACCOUNT,
  MAX_USER_BTC_TRANSFERS, BTC_SUPPLY, MINTER_INITIAL_SUPPLY,
  UPDATE_BALANCE_PROCESS_IDS, RETRIEVE_BTC_PROCESS_IDS,
  RESUBMIT_RETRIEVE_BTC_PROCESS_IDS, USER_BTC_ADDRESS, BTC_PROCESS_ID,
  LEDGER_PROCESS_ID, BTC_CANISTER_PROCESS_ID, HEARTBEAT_PROCESS_ID,
  BTC_TO_WITHDRAWAL(_)`
- Variables: `btc, btc_canister, utxos_states_addresses, available_utxos,
  finalized_utxos, locks, pending, submitted_transactions, balance,
  btc_canister_to_btc, minter_to_btc_canister, btc_canister_to_minter,
  minter_to_ledger, ledger_to_minter, next_request_id, resubmit_count, pc,
  nr_user_transfers, caller_account, new_utxos, amount, submitted,
  submitted_ids, spent, outputs, new_transaction`
- Required operators: `Init, Next, Spec, Inv_No_Unbacked_Ck_BTC,
  Inv_Available_Exist_On_The_BTC_Network, Inv_No_Locks_When_Done,
  Inv_BTC_Supply_Constant, Inv_Distinct_Utxo_Ids, No_BTC_Left_Behind,
  Fairness_Condition, Liveness_Spec`
- Required actions: `BTC, BTC_Canister, Ledger, Update_Balance(self),
  Retrieve_BTC(self), Heartbeat(self)`

Names and parameter order are exact.

## Deliverables

Write an executable `Solution.tla` module implementing this state machine.

## Source record
- https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/ckbtc/Ck_BTC.tla
- https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/README.md
