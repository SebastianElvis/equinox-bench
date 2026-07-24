# Natural-language formalization task

## Model

Model Internet Computer governance operations interacting with one ledger.
Finite process-id sets bound concurrent neuron claim, refresh, disburse, spawn,
split, merge, disburse-to-neuron, fee change, and maturity increase calls.
Accounts include governance subaccounts and one minting account.

## State

Record neurons and their reverse account index, neuron locks, next neuron
count, reward budget, minted and burned totals, governance-ledger request and
response channels, process locations and local call state, ledger balances,
and the number of spontaneous external transfers.

Initially there are no neurons, locks, messages, minted or burned funds.
Non-governance account balances are bounded nondeterministically, governance
accounts are available for allocation, and each operation process starts at
its entry point.

## Communication

Governance asks the atomic ledger to query balances or transfer funds. The
ledger replies with success or failure, applies fees, supports the minting
account, and may perform a bounded number of external transfers. Each neuron
operation locks the relevant neuron across its asynchronous ledger call.

## Transitions

- Claim creates a neuron only after its governance account has at least the
  minimum stake; refresh synchronizes cached stake with ledger balance.
- Disburse deducts fees, transfers an allowed amount to a user account, and
  updates cached stake only after the ledger result.
- Spawn, split, and disburse-to-neuron allocate a distinct governance account
  and child neuron, transfer the corresponding stake, and roll back or unlock
  correctly on failure.
- Merge transfers source stake and maturity into a target while preventing
  conflicting locks and preserving account/neuron indexes.
- Fee and maturity operations update their bounded fields while holding the
  neuron lock.
- The ledger services one request at a time; `Next` interleaves all governance
  operation instances with ledger steps.

## Faults

Ledger transfers may fail and unrelated external transfers may race governance
calls up to the configured cap. There are no Byzantine components or crashes.
Locks must always be released on completed error paths.

## Fairness

The source safety `Spec` has no explicit fairness. Do not add progress
assumptions to it.

## Properties

An unlocked neuron's cached stake may not exceed its account balance; minted
rewards never exceed the reward budget; neuron accounts are unique and
coherent with the reverse index; cached stake never underflows; every retained
neuron meets minimum stake; and regular balance plus burned/minted accounting
is conserved. Expose `Full_Invariant`.

## Observable Interface

- Constants: `Claim_Neuron_Process_Ids, Refresh_Neuron_Process_Ids,
  Disburse_Neuron_Process_Ids, Spawn_Neuron_Process_Ids,
  Disburse_To_Neuron_Process_Ids, Split_Neuron_Process_Ids,
  Merge_Neurons_Process_Ids, Ledger_Process_Id,
  Change_Neuron_Fee_Process_Ids, Increase_Neuron_Maturity_Process_Ids,
  Account_Ids, Governance_Account_Ids, Minting_Account_Id, MIN_STAKE,
  TRANSACTION_FEE, INITIAL_MAX_BALANCE, NUMBER_OF_TRANSFERS_CAP,
  MAX_NEURON_FEE, MAX_MATURITY`
- Variables: `neuron, neuron_id_by_account, locks, neuron_count,
  total_rewards, minted, burned, governance_to_ledger,
  ledger_to_governance, pc, balances, nr_transfers`
- Required operators: `Init, Next, Spec, Full_Invariant,
  Cached_Stake_Capped_By_Balance_When_Not_Locked,
  Total_Balance_Is_Constant_Modulo_Fees,
  Total_Minting_Does_Not_Exceed_Rewards, Neurons_Have_Unique_Accounts,
  Neuron_And_Account_Id_By_Neuron_Coherent, Cached_Stake_Not_Underflowing`
- Required actions: `Claim_Neuron(self), Refresh_Neuron(self),
  Disburse_Neuron(self), Spawn_Neuron(self), Disburse_To_Neuron(self),
  Split_Neuron(self), Merge_Neurons(self), Ledger,
  Change_Neuron_Fee(self), Increase_Neuron_Maturity(self)`

Names and parameter order are exact. The implementation may expose additional
translated local variables from the source process decomposition.

## Deliverables

Write an executable `Solution.tla` module implementing this state machine.

## Source record
- https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/governance-ledger/Governance.tla
- https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/README.md
