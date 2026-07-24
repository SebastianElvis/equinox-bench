# Natural-language formalization task

## Model

Model a single-region chunk allocator and stale-pointer lookup defense using
per-thread epochs, pair-atomic per-unit metadata, and a seqlock reread.
`Threads` is finite, `NumUnits` bounds units, and allocation spans are one or
two units. `MaxLocalEpoch` bounds each thread-local counter. `AllowWrap`
controls counter reuse, `SinglePayout` optionally forbids concurrent
deallocations of one unit, and `Null` denotes released metadata.

An epoch is either null or a pair of thread identity and positive local
counter. Each claimed unit atomically stores a base offset and epoch.

## State

`backOff` and `epoch` are per-unit pair-atomic metadata fields. At each chunk
base, `palloc`, `chunkEpoch`, and `chunkSpan` describe the chunk.
`localEpoch` is each thread's allocation counter and `allocGenOf` ghosts the
epoch owning a live slot. `pc` is the thread control state.

For an in-flight deallocation, `dUnit`, `dExpectEpoch`, `dMetaBackOff`,
`dMetaEpoch`, `dBase`, `dPalloc`, and `dChunkEpoch` are per-thread saved
registers. `staleRead` records an accepted stale identity. Initially every
unit is released, counters are 1, threads are idle, registers are null, and
`staleRead` is false.

## Shared-memory interaction

Allocation atomically publishes a claim's offsets, epoch, base identity, and
span. Deallocation lookup is split across selecting a live unit, atomically
loading its metadata pair, loading the computed base header, and rereading the
unit epoch before resolution. Reclaim and reuse may interleave between those
lookup steps.

## Transitions

- `A_Allocate(t)` chooses a free span, forms an epoch from `t` and its local
  counter, writes offsets and that epoch to every span unit, publishes the same
  epoch in the base header and live-slot ghost, and advances the local counter.
  Counter wrap to 1 occurs only when `AllowWrap` is true.
- `R_Reclaim(t)` chooses a base whose slot is no longer live, clears its header
  and span metadata, and marks every unit in its span released.
- `D_Start(t)` selects a live unit, optionally excludes another deallocator of
  that unit, saves its expected epoch, logically frees the live slot, and
  enters lookup.
- `D_LoadMeta(t)` atomically snapshots the selected unit's offset and epoch and
  computes its base. `D_LoadPal(t)` snapshots that base's allocator identity
  and header epoch.
- `D_Resolve(t)` rereads the unit epoch. Null metadata, null allocator, or a
  reread mismatch rejects the lookup. Otherwise, identity is accepted only
  when the loaded epoch equals the start epoch; an inconsistent base header or
  allocator identity sets `staleRead`. The action then clears every saved
  register and returns the thread to idle.

## Faults

The adversary interleaves reclaim and recycle between lookup loads and may
allow two mid-deallocations of one unit when `SinglePayout` is false. Epoch
wrap intentionally introduces ABA when `AllowWrap` is true. This is a
sequentially consistent safety model; weak-memory realizability is outside it.

## Fairness

No fairness condition is imposed.

## Properties

`Inv_NoStaleRead` requires `staleRead` to remain false.
`Inv_LiveSlotConsistent` requires every live slot to have non-null unit and
header identities with matching epochs. `Inv_BackOffInRange` requires each
claimed unit's computed base to remain in the region.

## Observable Interface

Expose exactly:

- Constants: `Threads`, `NumUnits`, `MaxLocalEpoch`, `AllowWrap`,
  `SinglePayout`, `Null`
- Variables: `backOff`, `epoch`, `palloc`, `chunkEpoch`, `chunkSpan`,
  `localEpoch`, `allocGenOf`, `pc`, `dUnit`, `dExpectEpoch`,
  `dMetaBackOff`, `dMetaEpoch`, `dBase`, `dPalloc`, `dChunkEpoch`,
  `staleRead`
- Actions: `A_Allocate(t)`, `R_Reclaim(t)`, `D_Start(t)`, `D_LoadMeta(t)`,
  `D_LoadPal(t)`, `D_Resolve(t)`
- Operators: `Units`, `EpochValues`, `SpanFree(u, span)`, `NextLocal(t)`,
  `ReclaimableBase(u)`, `Init`, `Next`, `Spec`, `Inv_NoStaleRead`,
  `Inv_LiveSlotConsistent`, `Inv_BackOffInRange`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases KAME's pinned
[thread-epoch seqlock reclamation model](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/tests/tlaplus/ChunkRecycle_threadepoch.tla),
[model report](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/tests/tlaplus/README.md),
and [C11 complement](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/tests/cds/cds_seqlock_recycle.c).
