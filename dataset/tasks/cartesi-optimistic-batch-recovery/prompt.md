# Natural-language formalization task

## Model

Model optimistic recovery for a sequencer that submits ordered batches to an
L1 account-nonce stream. Bound batch creation by `MaxBatchIndex`, L1 block
numbers by `MaxSafeBlock`, and declare a batch stale after
`MAX_WAIT_BLOCKS`. A batch's age is measured from the safe L1 block observed
when it was created.

## State

Maintain an ordered `spine` of batch records. Each record has a creation index,
color, creation safe block, inclusion block, wallet nonce, and batch nonce.
Colors are Gold (scheduler accepted), Silver (included and safe), Bronze
(included but not safe), Pending (closed but not included), and Tip (open).
Maintain invalid-branch counts alongside the spine.

Also record the next creation index and safe block, the next wallet nonce,
submitted batches from discarded branches as `zombies`, the next L1 nonce
slot, all included L1 entries, and the scheduler's input cursor and expected
batch nonce.

Initially there is one Tip at batch nonce zero, all counters are zero, and
there are no inclusions or zombies.

## Communication

The wallet assigns consecutive account nonces to all unsubmitted Pending
batches in spine order. L1 consumes exactly its next nonce slot. When a live
Pending batch and a zombie compete for that slot, either may win. Inclusion
block numbers are no earlier than the current safe block and do not decrease
relative to prior inclusions.

## Transitions

- `AdvanceTip` closes the Tip as Pending, assigns its batch nonce and a
  nondecreasing creation safe block, then appends a fresh Tip.
- `SubmitBatch` assigns consecutive wallet nonces to every unsubmitted
  Pending batch, starting no earlier than either the wallet's cursor or L1's
  next slot.
- `L1IncludeSpine` includes the matching Pending batch and colors it Silver
  if already safe, otherwise Bronze. It consumes the slot and removes a
  competing zombie.
- `L1IncludeZombie` includes the matching zombie. If a live Pending batch
  competed at that slot, reset every submitted Pending wallet nonce and move
  the wallet cursor past the consumed slot.
- `AdvanceSafeBlock` monotonically advances safety, turns newly safe Bronze
  batches Silver, and marks included records safe.
- `SchedulerStep` consumes the next safe L1 entry. It accepts only the
  expected batch nonce when the entry was not already stale at inclusion.
  Acceptance advances the expected nonce and promotes the corresponding
  Silver spine batch to Gold; rejection advances only the scheduler cursor.
- `Resolve` may run only when the oldest non-Gold spine batch is Silver, has a
  Gold parent, and was stale at inclusion. It discards that suffix, counts it
  invalid, creates zombies only from submitted Pending members, appends a new
  Tip, and resets the wallet cursor to L1's next slot.

## Faults

L1 ordering and inclusion timing are nondeterministic, and zombie transactions
may race replacement batches. There are no process crashes. The adversarial
behavior of interest is delayed inclusion and account-nonce competition.

## Fairness

No fairness is imposed. Every action may remain enabled indefinitely and the
behavior may stutter.

## Properties

Expose `TypeOK` and the conjunction `Inv`. The spine must be ordered by color
and safe block; Gold-only invariants must hold; batch nonces are contiguous;
L1 wallet nonces are unique; already consumed slots precede the L1 cursor; and
the scheduler never gets ahead of L1. Most importantly,
`schedulerExpected` always equals the number of Gold spine batches, including
after any zombie race.

## Observable Interface

- Constants: `MaxBatchIndex, MaxSafeBlock, MAX_WAIT_BLOCKS`
- Variables: `spine, invalid, nextIndex, currentSafeBlock, walletNonce,
  zombies, nextL1Slot, l1Included, schedulerCursor, schedulerExpected`
- Required operators: `Init, Next, Spec, TypeOK, Inv, ZombieSafety`
- Required actions: `AdvanceTip, SubmitBatch, L1IncludeSpine,
  L1IncludeZombie, L1Include, AdvanceSafeBlock, SchedulerStep, Resolve`

Names are exact. Auxiliary state and helper operators are allowed.

## Deliverables

Write an executable `Solution.tla` module, directly in TLA+ or as translatable
PlusCal, implementing this state machine and observable interface.

## Source record
This task is reconstructed from Cartesi's pinned, licensed optimistic recovery
model and recovery design documentation:

- https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/docs/recovery/history/optimistic.tla
- https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/docs/recovery/README.md
