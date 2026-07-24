# Natural-language formalization task

## Model

Model SNS governance calls interacting asynchronously with one atomic ledger.
Finite process sets bound concurrent claim, refresh, disburse, maturity merge,
maturity disbursement, split, fee-change, and maturity-increase calls.
Accounts include governance subaccounts and a minting account.

## State

Record neurons keyed by governance account, currently locked neurons, fresh
neuron count, reward budget, minted and burned totals, governance-ledger
request and response channels, process locations and call-local state, ledger
balances, and a bounded count of unrelated external transfers.

Initially no neuron, lock, message, mint, or burn exists. User balances are
bounded, governance accounts are available for neuron creation, and every
operation begins at its entry point.

## Communication

Governance issues balance queries and transfers. The ledger processes requests
atomically but returns responses in arbitrary order, reflecting inter-canister
response reordering. Transfers charge fees and may succeed or fail. A
governance operation holds its neuron lock while awaiting the response.

## Transitions

- Claim creates a neuron only for an unused governance account whose ledger
  balance meets minimum stake. Refresh synchronizes cached stake.
- Disburse transfers stake after fees and updates cached stake from the
  response.
- Merge maturity converts maturity into cached stake without exceeding the
  reward accounting. Disburse maturity creates and funds a new neuron account.
- Split creates a child governance account and divides stake while preserving
  minimum-stake constraints.
- Fee and maturity operations update bounded neuron fields.
- The ledger also permits a bounded number of unrelated transfers into
  governance accounts, creating races with refresh and claim.
- An idle process stutters only when all governance calls are done or unable
  to proceed.

## Faults

Ledger transfers may fail and responses may be reordered. Concurrent calls
may race on balances, but locks prevent conflicting neuron mutation. No
Byzantine component or crash is modeled.

## Fairness

The source `Spec` has no explicit fairness.

## Properties

For an unlocked neuron, cached stake cannot exceed ledger balance; minted
tokens never exceed total rewards; cached stake never underflows; retained
neurons meet minimum stake; and regular ledger balances plus minted/burned
accounting are conserved. Expose `Full_Invariant`.

## Observable Interface

- Constants: `Claim_Neuron_Process_Ids, Refresh_Neuron_Process_Ids,
  Disburse_Neuron_Process_Ids, Disburse_Maturity_Process_Ids,
  Merge_Maturity_Process_Ids, Split_Neuron_Process_Ids, Ledger_Process_Id,
  Change_Neuron_Fee_Process_Ids, Increase_Neuron_Maturity_Process_Ids,
  Idle_Process_Id, Account_Ids, Governance_Account_Ids, Minting_Account_Id,
  MIN_STAKE, TRANSACTION_FEE, INITIAL_MAX_BALANCE,
  NUMBER_OF_TRANSFERS_CAP, MAX_NEURON_FEE, MAX_MATURITY`
- Variables: `neuron, locks, neuron_count, total_rewards, minted, burned,
  governance_to_ledger, ledger_to_governance, pc, balances, nr_transfers`
- Required operators: `Init, Next, Spec, Full_Invariant,
  Cached_Stake_Capped_By_Balance_When_Not_Locked,
  Total_Balance_Is_Constant_Modulo_Fees,
  Total_Minting_Does_Not_Exceed_Rewards, Cached_Stake_Not_Underflowing,
  Neurons_Have_At_Least_Min_Stake`
- Required actions: `Claim_Neuron(self), Refresh_Neuron(self),
  Disburse_Neuron(self), Merge_Maturity(self), Disburse_Maturity(self),
  Split_Neuron(self), Ledger, Change_Neuron_Fee(self),
  Increase_Neuron_Maturity(self), Idle`

Names and parameter order are exact. Additional translated local variables
may be exposed.

## Deliverables

Write an executable `Solution.tla` module implementing this protocol.

## Source record
- https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/sns-governance-ledger/Governance.tla
- https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/README.md
