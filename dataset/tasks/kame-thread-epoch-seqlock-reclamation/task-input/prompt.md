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

`V2` and `V12` are per-unit pair-atomic metadata fields. At each chunk
base, `V14`, `V3`, and `V4` describe the chunk.
`V13` is each thread's allocation counter and `V1` ghosts the
epoch owning a live slot. `V15` is the thread control state. `V15` maps each
thread to one of four string values. The value `"idle"` means that the thread
has no deallocation in flight. The value `"d_loadmeta"` means that the thread
waits to snapshot the selected unit's metadata pair (`A2(t)`). The value
`"d_loadpal"` means that the thread waits to snapshot the base header
(`A3(t)`). The value `"d_resolve"` means that the thread waits to reread the
unit epoch and resolve the lookup (`A4(t)`).

For an in-flight deallocation, `V11`, `V7`, `V8`,
`V9`, `V5`, `V10`, and `V6` are per-thread saved
registers. `V16` records an accepted stale identity. Initially every
unit is released, counters are 1, threads are idle, registers are null, and
`V16` is false.

## Shared-memory interaction

Allocation atomically publishes a claim's offsets, epoch, base identity, and
span. Deallocation lookup is split across selecting a live unit, atomically
loading its metadata pair, loading the computed base header, and rereading the
unit epoch before resolution. Reclaim and reuse may interleave between those
lookup steps.

## Transitions

- `A1(t)` chooses a free span, forms an epoch from `t` and its local
  counter, writes offsets and that epoch to every span unit, publishes the same
  epoch in the base header and live-slot ghost, and advances the local counter.
  Counter wrap to 1 occurs only when `AllowWrap` is true.
- `A6(t)` chooses a base whose slot is no longer live, clears its header
  and span metadata, and marks every unit in its span released.
- `A5(t)` selects a live unit, optionally excludes another deallocator of
  that unit, saves its expected epoch, logically frees the live slot, and
  enters lookup.
- `A2(t)` atomically snapshots the selected unit's offset and epoch and
  computes its base. `A3(t)` snapshots that base's allocator identity
  and header epoch.
- `A4(t)` rereads the unit epoch. Null metadata, null allocator, or a
  reread mismatch rejects the lookup. Otherwise, identity is accepted only
  when the loaded epoch equals the start epoch; an inconsistent base header or
  allocator identity sets `V16`. The action then clears every saved
  register and returns the thread to idle.

## Faults

The adversary interleaves reclaim and recycle between lookup loads and may
allow two mid-deallocations of one unit when `SinglePayout` is false. Epoch
wrap intentionally introduces ABA when `AllowWrap` is true. This is a
sequentially consistent safety model; weak-memory realizability is outside it.

## Fairness

No fairness condition is imposed.

## Properties

`O4` requires `V16` to remain false.
`O3` requires every live slot to have non-null unit and
header identities with matching epochs. `O2` requires each
claimed unit's computed base to remain in the region.

## Observable Interface

Expose exactly:

- Constants: `Threads`, `NumUnits`, `MaxLocalEpoch`, `AllowWrap`,
  `SinglePayout`, `Null`
- Variables: `V2`, `V12`, `V14`, `V3`, `V4`,
  `V13`, `V1`, `V15`, `V11`, `V7`,
  `V8`, `V9`, `V5`, `V10`, `V6`,
  `V16`
- Actions: `A1(t)`, `A6(t)`, `A5(t)`, `A2(t)`,
  `A3(t)`, `A4(t)`
- Operators: `O8`, `O1`, `O7(u, span)`, `O5(t)`,
  `O6(u)`, `Init`, `Next`, `Spec`, `O4`,
  `O3`, `O2`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
