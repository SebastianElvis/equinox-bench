# Natural-language formalization task

## Model

Model one allocator chunk at bitmap-word granularity with one owning thread
and cross-thread free/flush operations. `Threads` is finite, `OwnerThread` is
its member, and each slot is a word/bit pair drawn from the ranges defined by
`NumWords` and `BitsPerWord`. Both `NumWords` and `BitsPerWord` are positive
integers. `MaxOps` is a nonnegative integer that bounds each thread's
allocation budget, so a reachable `opsLeft[t]` is an integer from zero
through `MaxOps`, inclusive. `Null` is an absent local slot.

## State

`mflags` is the set of claimed word/bit slots. `flagsPacked` records the
number of nonempty bitmap words, whether the owner bit is set, and whether the
chunk is alive. `pc` is each thread's microscopic control.

`localOldv` and `localBit` hold allocation snapshots and choices.
`localExitWasReleaser` and `localFlushWasReleaser` capture, at their atomic
operations, whether an owner clear or cross-side decrement reached zero.
`owned`, `tlsFree`, and `crossBatch` track live, locally freed, and remotely
queued slots. `opsLeft` is the budget and `reclaimed` is the ordered reclaim
history.

Initially no bits are set, the count is zero, the owner and alive flags are
true, threads are idle, local state and holding sets are empty, budgets equal
`MaxOps`, and no reclaim occurred.

## Shared-memory interaction

Only the owner allocates. It reads the bitmap, chooses a free bit, claims it
with a per-word compare-and-swap, and separately increments the packed count
only when that word changed from empty to nonempty. Owner frees enter a TLS
list without clearing the bit. Nonowners enqueue a transferred slot and later
flush it by clearing its bit; a word becoming empty decrements the packed
count.

## Transitions

- `A_ReadFlags(t)`, `A_PickBit(t)`, and `A_CAS(t)` snapshot, choose, and
  compare-and-swap one owner allocation. CAS observes changes only within the
  chosen word and retries on mismatch.
- `A_BumpCount(t)` separately increments the count if the claimed word was
  empty in the saved snapshot. `A_Done(t)` consumes one operation budget.
- `F_OwnerPush(t)` and `F_OwnerPushDone(t)` move an owner-held slot to its TLS
  free list without changing bitmap accounting.
- `F_CrossEnqueue(u)` transfers a slot from its holder into a nonowner's cross
  batch; `F_CrossEnqueueDone(u)` returns the freer to idle.
- `F_FlushBit(u)` clears one queued bit. If its word becomes empty, it
  decrements the count and records whether count reached zero while the owner
  bit was clear. `F_FlushCheckRel(u)` sends that unique releaser to reclaim or
  back to idle.
- `O_OwnerRelease(t)` may clear the owner bit from an idle, owner-marked,
  zero-count chunk. `O_OwnerExit(t)` performs the same atomic owner-bit clear
  after the owner's budget is exhausted. Both capture whether the atomic
  result reached zero. `O_OwnerExitCheck(t)` proceeds to reclaim only for that
  captured result, otherwise exits.
- `X_Reclaim(t)` appends the reclaimer, marks the chunk dead, and exits.

## Faults

There are no crashes. Compare-and-swap may fail through adversarial
interleaving. Allocation's bit publication and count increment are separate
atomic steps, exposing the suspected premature-owner-release window.

## Fairness

No fairness condition is imposed; the model is safety-only.

## Properties

`Inv_NoDoubleClaim` forbids two owners of one slot.
`Inv_AtMostOneReclaim` forbids double deletion.
`Inv_NoUseAfterReclaim` forbids live holdings after death.
At quiescent controls, `Inv_FlagsPackedConsistency` equates packed count with
nonempty bitmap words and `Inv_BitmapAccountedFor` locates every set bit in an
owned, TLS-free, or cross-batch set.

The exact `PCs` control-location set is:

- `"idle"`, `"alloc_read"`, `"alloc_pick"`, `"alloc_cas"`, `"alloc_bump"`,
  `"alloc_done"`, `"free_owner_push"`, `"free_cross_enq"`, `"flush_cas"`,
  `"flush_check_rel"`, `"owner_exit_and"`, `"owner_exit_check"`, `"reclaim"`,
  and `"exited"`.

The property operators have the following source semantics:

- `Inv_NoDoubleClaim` requires the per-thread `owned` sets to be pairwise
  disjoint.
- `Inv_AtMostOneReclaim` limits the reclaim history to at most one entry.
- `Inv_NoUseAfterReclaim` requires every per-thread `owned` set to be empty
  once `flagsPacked.alive` is false; bookkeeping may still remain in
  `tlsFree` or `crossBatch`.
- `Quiescent` means every thread is at `"idle"` or `"exited"`.
- `Inv_FlagsPackedConsistency` requires, at quiescence, that
  `flagsPacked.count` equal the number of bitmap words containing at least
  one set slot.
- `Inv_BitmapAccountedFor` requires, at quiescence, that each set bitmap slot
  occur in some thread's `owned`, `tlsFree`, or `crossBatch` set.

## Observable Interface

Expose exactly:

- Constants: `Threads`, `OwnerThread`, `NumWords`, `BitsPerWord`, `MaxOps`,
  `Null`
- Variables: `mflags`, `flagsPacked`, `pc`, `localOldv`, `localBit`,
  `localExitWasReleaser`, `localFlushWasReleaser`, `owned`, `tlsFree`,
  `crossBatch`, `opsLeft`, `reclaimed`
- Actions: `A_ReadFlags(t)`, `A_PickBit(t)`, `A_CAS(t)`, `A_BumpCount(t)`,
  `A_Done(t)`, `F_OwnerPush(t)`, `F_OwnerPushDone(t)`,
  `F_CrossEnqueue(u)`, `F_CrossEnqueueDone(u)`, `F_FlushBit(u)`,
  `F_FlushCheckRel(u)`, `O_OwnerRelease(t)`, `O_OwnerExit(t)`,
  `O_OwnerExitCheck(t)`, `X_Reclaim(t)`
- Operators: `Words`, `BitsInWord`, `Slots`, `WordOf(s)`,
  `SlotsInWord(set, w)`, `NumNonZeroWords(set)`, `PCs`, `Init`, `Next`,
  `Spec`, `Inv_NoDoubleClaim`, `Inv_AtMostOneReclaim`,
  `Inv_NoUseAfterReclaim`, `Quiescent`, `Inv_FlagsPackedConsistency`,
  `Inv_BitmapAccountedFor`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases KAME's pinned
[microscopic chunk-allocation model](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/tests/tlaplus/ChunkAlloc_microscopic.tla)
and [formal-model report](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/tests/tlaplus/README.md).
