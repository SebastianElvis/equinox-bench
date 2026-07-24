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

- the sequence of confirmed blocks;
- the set selected for the next block;
- the public mempool;
- signatures and secrets learned from published transactions;
- the signatures or secrets currently known by Alice and Bob; and
- for each block height, the transactions that first became enabled there.

A transaction records its identity, supplied signatures or secrets, sender,
destination, and whether it came from the mempool, the miner, fee bumping, or
direct information sharing.

The contract transaction graph contains these stages:

1. Alice locks A. From this output the protocol may proceed through success,
   first refund, revoke, or a direct spend of A.
2. Bob locks B. This output can be spent by presenting Alice's or Bob's secret.
3. The success branch requires both ordinary signatures and Bob's secret. It
   pays A to Bob.
4. The first refund branch has an absolute delay. It can pay Bob immediately
   with both signatures, or pay Alice after one additional relative day.
5. The revoke branch has a later absolute delay. It may directly spend A,
   enter a second refund branch, or enter a timeout branch.
6. The second refund branch has a one-day relative delay and pays A to Alice.
7. The timeout branch has a two-day relative delay and pays A to Bob.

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
outcome.

## Observable interface

Expose the four parameters and the six state components described above. Keep
separate named transitions for Alice, Bob, the deadline monitor, adding a
transaction to the next block, mining a block, and updating first-enabled
heights. Also expose the initial-state predicate, the complete next-step
relation, the fair behavior, the safety checks, and the eventual-finish check.

Auxiliary state is allowed, but it must not change the visible behaviors.

## Deliverables

Write an executable `Solution.tla` module for this state machine.

## Source record
- https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/README.md
- https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/SASwap.tla
- https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/SASwap.cfg
- https://lists.linuxfoundation.org/pipermail/bitcoin-dev/2020-May/017846.html
