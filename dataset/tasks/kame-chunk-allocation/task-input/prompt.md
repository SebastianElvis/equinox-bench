# Natural-language formalization task

## Model

Model one allocator chunk at bitmap-word granularity with one owning thread
and cross-thread free/flush operations. `Threads` is finite, `OwnerThread` is
its member, and each slot is a word/bit pair drawn from the ranges defined by
`NumWords` and `BitsPerWord`. Both `NumWords` and `BitsPerWord` are positive
integers. `MaxOps` is a nonnegative integer that bounds each thread's
allocation budget, so a reachable `V8[t]` is an integer from zero
through `MaxOps`, inclusive. `Null` is an absent local slot.

## State

`V7` is the set of claimed word/bit slots. `V2` records the
number of nonempty bitmap words, whether the owner bit is set, and whether the
chunk is alive. `V10` is each thread's microscopic control.

`V6` and `V3` hold allocation snapshots and choices.
`V4` and `V5` capture, at their atomic
operations, whether an owner clear or cross-side decrement reached zero.
`V9`, `V12`, and `V1` track live, locally freed, and remotely
queued slots. `V8` is the budget and `V11` is the ordered reclaim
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

- `A5(t)`, `A4(t)`, and `A2(t)` snapshot, choose, and
  compare-and-swap one owner allocation. CAS observes changes only within the
  chosen word and retries on mismatch.
- `A1(t)` separately increments the count if the claimed word was
  empty in the saved snapshot. `A3(t)` consumes one operation budget.
- `A10(t)` and `A11(t)` move an owner-held slot to its TLS
  free list without changing bitmap accounting.
- `A6(u)` transfers a slot from its holder into a nonowner's cross
  batch; `A7(u)` returns the freer to idle.
- `A8(u)` clears one queued bit. If its word becomes empty, it
  decrements the count and records whether count reached zero while the owner
  bit was clear. `A9(u)` sends that unique releaser to reclaim or
  back to idle.
- `A14(t)` may clear the owner bit from an idle, owner-marked,
  zero-count chunk. `A12(t)` performs the same atomic owner-bit clear
  after the owner's budget is exhausted. Both capture whether the atomic
  result reached zero. `A13(t)` proceeds to reclaim only for that
  captured result, otherwise exits.
- `A15(t)` appends the reclaimer, marks the chunk dead, and exits.

## Faults

There are no crashes. Compare-and-swap may fail through adversarial
interleaving. Allocation's bit publication and count increment are separate
atomic steps, exposing the suspected premature-owner-release window.

## Fairness

No fairness condition is imposed; the model is safety-only.

## Properties

`O5` forbids two owners of one slot.
`O2` forbids double deletion.
`O6` forbids live holdings after death.
At quiescent controls, `O4` equates packed count with
nonempty bitmap words and `O3` locates every set bit in an
owned, TLS-free, or cross-batch set.

The exact `O8` control-location set is:

- `"idle"`, `"alloc_read"`, `"alloc_pick"`, `"alloc_cas"`, `"alloc_bump"`,
  `"alloc_done"`, `"free_owner_push"`, `"free_cross_enq"`, `"flush_cas"`,
  `"flush_check_rel"`, `"owner_exit_and"`, `"owner_exit_check"`, `"reclaim"`,
  and `"exited"`.

The property operators have the following source behavior:

- `O5` requires the per-thread `V9` sets to be pairwise
  disjoint.
- `O2` limits the reclaim history to at most one entry.
- `O6` requires every per-thread `V9` set to be empty
  once `V2.alive` is false; bookkeeping may still remain in
  `V12` or `V1`.
- `O9` means every thread is at `"idle"` or `"exited"`.
- `O4` requires, at quiescence, that
  `V2.count` equal the number of bitmap words containing at least
  one set slot.
- `O3` requires, at quiescence, that each set bitmap slot
  occur in some thread's `V9`, `V12`, or `V1` set.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `BitsPerWord`, `MaxOps`, `Null`, `NumWords`, `OwnerThread`, `Threads`
- Variables: `V1`, `V10`, `V11`, `V12`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1(t)`, `A10(t)`, `A11(t)`, `A12(t)`, `A13(t)`, `A14(t)`, `A15(t)`, `A2(t)`, `A3(t)`, `A4(t)`, `A5(t)`, `A6(u)`, `A7(u)`, `A8(u)`, `A9(u)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11(set, w)`, `O12(s)`, `O13`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7(set)`, `O8`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
