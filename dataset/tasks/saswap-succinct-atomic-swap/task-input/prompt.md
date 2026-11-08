# Natural-language formalization task

## Model

Specify a succinct atomic swap between Alice and Bob. Alice starts with asset
A and Bob starts with asset B. One side uses a UTXO-style transaction graph.
The other side does not need a transaction timelock feature.

The model has a single abstract miner and a sequence of confirmed blocks. It
does not model forks, chain reorganization, fees, or mempool priority. Treat one
model block as the chosen confirmation-safety interval.

The parameters control the number of blocks per day, the maximum number of
days that an enabled transaction may stall, whether a participant may send a
transaction directly to the miner, and whether participants may act
irrationally.

## State

Track:

- `V1`, the sequence of confirmed blocks; each block is a set of transaction
  records;
- `V3`, the set of transaction records selected for the next block;
- `V2`, the public mempool, a set of transaction records;
- `V5`, the set of published or directly shared transaction records; their
  signatures and secrets are the learned knowledge;
- `V6`, a function from `"Alice"` and `"Bob"` to the set of signatures or
  secrets that each participant currently knows; and
- `V4`, a sequence of sets of transaction records, one entry for each block
  height. Its entry at position h + 1 holds the transactions that first became
  enabled while h blocks were confirmed.

A transaction is a record with five fields:

- `"id"`: its identity, a string;
- `"ss"`: its set of supplied signatures or secrets;
- `"by"`: its sender, `"Alice"` or `"Bob"`;
- `"to"`: its destination, `"Contract"` for a contract-stage transaction or
  the paid participant for a terminal spend; and
- `"via"`: its origin, `"mempool"`, `"miner"`, `"fee-bump"`, or `"direct"`
  for direct information sharing. Records in `V4` use `"enabled"`.

The signatures and secrets are `"sigAlice"`, `"sigBob"`, `"secretAlice"`, and
`"secretBob"`. Alice knows `"sigAlice"` and `"secretAlice"` initially. Bob
knows `"sigBob"` and `"secretBob"` initially.

The contract transaction graph contains these stages:

1. Alice locks A with `"tx_lock_A"`. From this output the protocol may
   proceed through success, first refund, revoke, or a direct spend of A with
   `"tx_spend_A"`.
2. Bob locks B with `"tx_lock_B"`. This output can be spent by presenting
   Alice's or Bob's secret with `"tx_spend_B"`.
3. The success branch `"tx_success"` requires both ordinary signatures and
   Bob's secret. It pays A to Bob with `"tx_spend_success"`.
4. The first refund branch `"tx_refund_1"` has an absolute delay. It can pay
   Bob immediately with both signatures through `"tx_spend_refund_1_bob"`, or
   pay Alice after one additional relative day through
   `"tx_spend_refund_1_alice"`.
5. The revoke branch `"tx_revoke"` has a later absolute delay. It may directly
   spend A with `"tx_spend_revoke"`, enter a second refund branch, or enter a
   timeout branch.
6. The second refund branch `"tx_refund_2"` has a one-day relative delay and
   pays A to Alice with `"tx_spend_refund_2"`.
7. The timeout branch `"tx_timeout"` has a two-day relative delay and pays A
   to Bob with `"tx_spend_timeout"`.

Conflicting children spend the same parent output. A confirmed conflicting
transaction permanently invalidates the other branch and its descendants.

## Communication

The protocol has four phases.

- In phase 0, Alice shares her signatures for revoke and timeout. Bob shares
  his signatures for first refund, revoke, second refund, and timeout.
- Phase 1 starts after these signatures are available. Alice publishes the
  transaction that locks A.
- Phase 2 starts when the A lock is confirmed. Bob publishes the B lock.
- Phase 3 starts when the B lock is confirmed. Alice and Bob exchange the
  remaining key or secret, publish the success transaction, or take a refund,
  revoke, or timeout path.

Published transactions reveal their included signatures and secrets. The B
spend is a special case: its secret is used as a signing key and is not revealed
as a plain secret.

Rational participants prefer a terminal spend when one is available. Alice
must not reveal her secret after learning Bob's secret, except when spending B.
She must not publish the first refund after sharing the success transaction.
Irrational participants may ignore these priorities and safety rules.

## Transitions

A participant may send a spendable transaction to the public mempool before
its hard deadline. If direct miner delivery is enabled, a participant may send
a spendable transaction straight to the next block without public knowledge.

The miner may move a valid mempool transaction to the next block. When it mines
the block, it confirms the selected transactions, removes conflicting mempool
transactions, clears the next-block set, and publishes knowledge from directly
delivered transactions.

When a mempool transaction is one block from its hard deadline, a monitor must
fee-bump it and any required parent into the next block, while removing
conflicts. Empty blocks are allowed only after the first lock is confirmed and
only while an unfinished transaction still has a reachable soft deadline.

Absolute timelocks use block height. Relative timelocks start at the confirming
height of the parent. Record when each remaining transaction first becomes
enabled so that the stalling limit can define its soft deadline.

## Initial state and termination

Start with no blocks, no pending block, an empty mempool, and no shared
knowledge. Alice initially knows her signature and secret. Bob initially knows
his signature and secret.

The contract finishes in one of four ways:

- success: Alice receives B and Bob receives A;
- abort: Alice recovers A and Bob keeps B, or Bob never sends the B lock;
- timeout: the timeout spend confirms before Alice learns Bob's secret; or
- an unnatural loss caused by irrational behavior.

After a finished outcome, allow only stuttering.

## Faults

The model does not include crashes, chain forks, or message loss. The modeled
adversarial choices are participant delay up to the stalling bound,
out-of-order publication of otherwise enabled transactions, direct delivery
to the miner when enabled, and unsafe actions by irrational participants.

## Fairness

Weak fairness applies to the combined next-step relation, so an enabled
unfinished contract cannot be ignored forever.

## Properties

Check that exactly one phase is active. For rational participants, both secrets
are never available at the same time, no unexpected first-refund payment to Bob
is sent, and one participant never receives both assets. Conflicting
transactions must not coexist in confirmed or next-block state, or in
confirmed and mempool state. Every sent transaction must satisfy its absolute
or relative timelock. Abort, timeout, and success states must have the expected
remaining transactions. Every fair behavior must eventually reach a finished
outcome. `O1` and `O2` are both `1`. `O3` and `O4` are both false.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `BLOCKS_PER_DAY`, `MAX_DAYS_STALLING`, `PARTICIPANTS_IRRATIONAL`, `STEALTHY_SEND_POSSIBLE`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
