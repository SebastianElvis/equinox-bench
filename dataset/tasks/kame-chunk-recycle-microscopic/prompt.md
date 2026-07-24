# Natural-language formalization task

## Model

Model address-level lookup while chunks are reclaimed and recycled within one
bounded region. `Threads`, `NumUnits`, and `MaxGen` bound participants, units,
and chunk generations. `FreeBeforeLookup` chooses permissive early logical
free versus faithful free-after-lookup. `SinglePayout` optionally forbids two
deallocations of one unit. `Null` is an absent register.

## State

Per unit, `claim` and `ready` are ownership/header-valid flags and `backOff`
locates the chunk base. At bases, `palloc` is a generation identity and
`chunkSpan` is the layout size. `gen` is the next identity and `allocGenOf`
ghosts the generation of a live slot.

Per thread, `pc`, `dUnit`, `dBaseOff`, `dBase`, `dPalloc`, and `dExpectGen`
represent the split lookup. `staleRead` records resolving an old address to a
different nonzero generation. Initially the region and registers are empty,
generation is 1, threads are idle, and the flag is false.

## Shared-memory interaction

Allocation claims a one- or two-unit free span and publishes offsets, header,
ready state, and a live slot. Reclaim clears a chunk with no live slot.
Deallocation performs two separate unsynchronized loads: unit back-offset and
then allocator identity at the resulting base. Recycle may occur between them.

## Transitions

`A_Allocate(t)` chooses a free span while within `MaxGen`, publishes the new
generation and layout, registers a live base slot, and increments generation.
`R_Reclaim(t)` chooses a base with no live slot and clears its ready, header,
offset, claim, and span state.

`D_Start(t)` selects a live unit, records its expected generation, and starts
lookup. With `FreeBeforeLookup`, it immediately clears the live-slot ghost;
otherwise it remains pinned. `D_LoadBack(t)` snapshots the back-offset and
computes a base. `D_LoadPal(t)` snapshots that base's allocator identity.
`D_Resolve(t)` treats zero identity as foreign; a nonzero identity unequal to
the expected generation sets `staleRead`. It clears all registers and, in the
faithful variant, releases the live slot only now.

## Faults

The permissive variant allows reclaim during lookup and exposes the missing
generation check. The faithful variant keeps the slot live through lookup.
Double payout may be allowed or forbidden. There are no crashes or weak-memory
effects.

## Fairness

No fairness condition is imposed; the model is safety-only.

## Properties

`Inv_NoStaleRead` keeps the bug flag false.
`Inv_LiveSlotImpliesClaimed` keeps every live slot on a claimed nonzero chunk.
`Inv_BackOffPointsToBase` keeps claimed-unit base arithmetic in range.

## Observable Interface

Expose exactly:

- Constants: `Threads`, `NumUnits`, `MaxGen`, `FreeBeforeLookup`,
  `SinglePayout`, `Null`
- Variables: `claim`, `ready`, `backOff`, `palloc`, `chunkSpan`, `gen`,
  `allocGenOf`, `pc`, `dUnit`, `dBaseOff`, `dBase`, `dPalloc`, `dExpectGen`,
  `staleRead`
- Actions: `A_Allocate(t)`, `R_Reclaim(t)`, `D_Start(t)`, `D_LoadBack(t)`,
  `D_LoadPal(t)`, `D_Resolve(t)`
- Operators: `Units`, `SpanFree(u, span)`, `ChunkBaseUnits`,
  `ReclaimableBase(u)`, `Init`, `Next`, `Spec`, `Inv_NoStaleRead`,
  `Inv_LiveSlotImpliesClaimed`, `Inv_BackOffPointsToBase`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases KAME's pinned
[microscopic chunk-recycle model](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/tests/tlaplus/ChunkRecycle_microscopic.tla)
and [formal-model report](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/tests/tlaplus/README.md).
