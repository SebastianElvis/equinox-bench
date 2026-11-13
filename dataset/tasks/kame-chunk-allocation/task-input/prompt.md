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

The helper operators and value shapes are as follows:

- `O13` is the set of word indices, the integers from 0 through
  `NumWords - 1`. `O1` is the set of bit positions in a word, the integers
  from 0 through `BitsPerWord - 1`.
- `O10` is the set of all slots. Each slot is a two-element tuple
  `<<w, b>>`, where `w` is in `O13` and `b` is in `O1`.
- `O12(s)` returns the word index of slot `s`, the first tuple element.
  `O11(set, w)` returns the slots in `set` whose word index is `w`.
  `O7(set)` returns the number of word indices that have at least one slot
  in `set`.
- `V7` is a set of slots.
- `V2` is a record with exactly three fields. The field names are count,
  owned, and alive. The count field is an integer. The owned field is the
  owner bit, a Boolean. The alive field is a Boolean.
- `V10` is a function from `Threads` to one control-location string from
  `O8`.
- `V6` is a function from `Threads` to a set of slots.
- `V3` is a function from `Threads` to one slot or `Null`.
- `V4` and `V5` are each a function from `Threads` to a Boolean.
- `V9`, `V12`, and `V1` are each a function from `Threads` to a set of
  slots.
- `V8` is a function from `Threads` to an integer.
- `V11` is a sequence of thread identifiers in reclaim order.

Initially `V7` is the empty set, and `V2` has count zero, owned true, and
alive true. Every thread is at `"idle"`. For every thread, `V6` is the
empty set, `V3` is `Null`, and `V4` and `V5` are false. For every thread,
the `V9`, `V12`, and `V1` sets are empty, and `V8` equals `MaxOps`. `V11` is
the empty sequence.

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
  empty in the saved snapshot. `A3(t)` consumes one operation budget and
  resets `V3[t]` to `Null`.
- `A10(t)` and `A11(t)` move an owner-held slot to its TLS
  free list without changing bitmap accounting.
- `A6(u)` transfers a slot from its holder into a nonowner's cross
  batch; `A7(u)` returns the freer to idle.
- `A8(u)` clears one queued bit and stores that slot in `V3[u]`. If its
  word becomes empty, it decrements the count and records in `V5[u]` whether
  count reached zero while the owner bit was clear. Otherwise it sets
  `V5[u]` to false. `A9(u)` sends that unique releaser to reclaim or
  back to idle, and resets `V3[u]` to `Null`.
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

Expose exactly:

- Constants: `Threads`, `OwnerThread`, `NumWords`, `BitsPerWord`, `MaxOps`,
  `Null`
- Variables: `V7`, `V2`, `V10`, `V6`, `V3`,
  `V4`, `V5`, `V9`, `V12`,
  `V1`, `V8`, `V11`
- Actions: `A5(t)`, `A4(t)`, `A2(t)`, `A1(t)`,
  `A3(t)`, `A10(t)`, `A11(t)`,
  `A6(u)`, `A7(u)`, `A8(u)`,
  `A9(u)`, `A14(t)`, `A12(t)`,
  `A13(t)`, `A15(t)`
- Operators: `O13`, `O1`, `O10`, `O12(s)`,
  `O11(set, w)`, `O7(set)`, `O8`, `Init`, `Next`,
  `Spec`, `O5`, `O2`,
  `O6`, `O9`, `O4`,
  `O3`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
