# Natural-language formalization task

## Model

Model preemptive recovery for a sequencer that submits ordered batches to an
L1 account-nonce stream. Bound batch creation by `MaxBatchIndex`, L1 block
numbers by `MaxSafeBlock`, and wallet nonces by `MaxWalletNonce`. A batch is
stale after `MAX_WAIT_BLOCKS` relative either to its inclusion or to the
current safe block.

## State

Maintain an ordered `spine` of batch records with creation index, color,
creation safe block, inclusion block, wallet nonce, and batch nonce. Colors
are Gold, Silver, Bronze, Pending, and Tip. Maintain per-position discarded
branch counts, the creation and safe-block counters, the wallet and L1 nonce
cursors, included L1 entries, the scheduler cursor and expected batch nonce,
and submitted batches removed by a recovery cascade as `deadBatches`.

Initialize with a Gold genesis sentinel at batch and wallet nonce zero,
followed by an open Tip. L1 and the scheduler have consumed the sentinel and
both next cursors start at one.

## Communication

The wallet assigns consecutive account nonces to all unsubmitted Pending
batches in spine order. L1 consumes slots in nonce order. At a live or dead
batch's slot, either that transaction or a flush no-op may win. Inclusion
block numbers are monotone and no earlier than the current safe block.

## Transitions

- `AdvanceTip` closes the Tip as Pending and appends a fresh Tip whose
  creation safe block is the current one.
- `SubmitBatch` assigns bounded consecutive wallet nonces to all unsubmitted
  Pending batches.
- `L1IncludeSpine` includes a live batch as Bronze or Silver.
  `L1SkipSpine` models a flush no-op winning, consumes the slot, and removes
  the live batch's wallet nonce.
- `L1IncludeDead` includes a dead batch; `L1SkipDead` lets the flush no-op
  consume its slot and removes it. `L1Include` chooses among these cases.
- `AdvanceSafeBlock` advances L1 safety and promotes safe Bronze batches.
- `SchedulerStep` processes a safe inclusion, accepting only the expected,
  non-stale batch nonce and promoting its Silver spine record to Gold.
  `SchedulerSkip` advances across a consumed slot with no included record.
- `Resolve` cascades from the oldest non-Gold batch when it is either a stale
  Silver batch or a Tip that aged past the threshold. Preserve the Gold
  prefix, count the discarded suffix, turn submitted Pending members into
  dead batches, and append a new Tip. Do not rewind the wallet nonce: recovery
  submissions must follow every dead-batch slot.

## Faults

L1 timing and the winner between a transaction and its flush no-op are
nondeterministic. Dead transactions can still be mined after recovery. There
are no explicit process crashes.

## Fairness

No fairness is imposed; stuttering and indefinitely delayed actions are
allowed.

## Properties

Expose `TypeOK` and `Inv`. Batch nonces must remain contiguous, invalid records
may occur only below a Gold parent, L1 wallet nonces are unique, scheduler and
L1 cursors remain ordered, and a dead batch has not already been included.
The central safety condition is that `schedulerExpected` always equals the
number of Gold spine batches, even when flush no-ops create stream gaps and
dead transactions later appear.

## Observable Interface

- Constants: `MaxBatchIndex, MaxSafeBlock, MAX_WAIT_BLOCKS, MaxWalletNonce`
- Variables: `spine, invalid, nextIndex, currentSafeBlock, walletNonce,
  nextL1Slot, l1Included, schedulerCursor, schedulerExpected, deadBatches`
- Required operators: `Init, Next, Spec, TypeOK, Inv, ZombieSafety`
- Required actions: `AdvanceTip, SubmitBatch, L1IncludeSpine, L1SkipSpine,
  L1IncludeDead, L1SkipDead, L1Include, AdvanceSafeBlock, SchedulerStep,
  SchedulerSkip, Resolve`

Names are exact. Auxiliary state and helper operators are allowed.

## Deliverables

Write an executable `Solution.tla` module, directly in TLA+ or as translatable
PlusCal, implementing this state machine and observable interface.

## Source record
This task is reconstructed from Cartesi's pinned, licensed preemptive recovery
model and recovery design documentation:

- https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/docs/recovery/preemptive.tla
- https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/docs/recovery/README.md
