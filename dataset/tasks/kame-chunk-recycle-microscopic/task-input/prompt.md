# Natural-language formalization task

## Model

Model address-level lookup while chunks are reclaimed and recycled within one
bounded region. `Threads`, `NumUnits`, and `MaxGen` bound participants, units,
and chunk generations. `FreeBeforeLookup` chooses permissive early logical
free versus faithful free-after-lookup. `SinglePayout` optionally forbids two
deallocations of one unit. `Null` is an absent register.

## State

Per unit, `V4` and `V13` are ownership/header-valid flags and `V2`
locates the chunk base. At bases, `V11` is a generation identity and
`V3` is the layout size. `V10` is the next identity and `V1`
ghosts the generation of a live slot.

Per thread, `V12`, `V9`, `V6`, `V5`, `V8`, and `V7`
represent the split lookup. `V12` holds the control label of each thread.
A thread at `"idle"` has no lookup in progress and can allocate, reclaim, or
start a lookup. `A5(t)` moves the thread to `"d_loadback"`. At
`"d_loadback"`, the next step is the back-offset load of `A2(t)`, which moves
the thread to `"d_loadpal"`. At `"d_loadpal"`, the next step is the identity
load of `A3(t)`, which moves the thread to `"d_resolve"`. At `"d_resolve"`,
the next step is the resolution of `A4(t)`, which returns the thread to
`"idle"`. `V14` records resolving an old address to a
different nonzero generation. Initially the region and registers are empty,
generation is 1, threads are idle, and the flag is false.

## Shared-memory interaction

Allocation claims a one- or two-unit free span and publishes offsets, header,
ready state, and a live slot. Reclaim clears a chunk with no live slot.
Deallocation performs two separate unsynchronized loads: unit back-offset and
then allocator identity at the resulting base. Recycle may occur between them.

## Transitions

`A1(t)` chooses a free span while within `MaxGen`, publishes the new
generation and layout, registers a live base slot, and increments generation.
`A6(t)` chooses a base with no live slot and clears its ready, header,
offset, claim, and span state.

`A5(t)` selects a live unit, records its expected generation, and starts
lookup. With `FreeBeforeLookup`, it immediately clears the live-slot ghost;
otherwise it remains pinned. `A2(t)` snapshots the back-offset and
computes a base. `A3(t)` snapshots that base's allocator identity.
`A4(t)` treats zero identity as foreign; a nonzero identity unequal to
the expected generation sets `V14`. It clears all registers and, in the
faithful variant, releases the live slot only now.

## Faults

The permissive variant allows reclaim during lookup and exposes the missing
generation check. The faithful variant keeps the slot live through lookup.
Double payout may be allowed or forbidden. There are no crashes or weak-memory
effects.

## Fairness

No fairness condition is imposed; the model is safety-only.

## Properties

`O4` keeps the bug flag false.
`O3` keeps every live slot on a claimed nonzero chunk.
`O2` keeps claimed-unit base arithmetic in range.

## Observable Interface

Expose exactly:

- Constants: `Threads`, `NumUnits`, `MaxGen`, `FreeBeforeLookup`,
  `SinglePayout`, `Null`
- Variables: `V4`, `V13`, `V2`, `V11`, `V3`, `V10`,
  `V1`, `V12`, `V9`, `V6`, `V5`, `V8`, `V7`,
  `V14`
- Actions: `A1(t)`, `A6(t)`, `A5(t)`, `A2(t)`,
  `A3(t)`, `A4(t)`
- Operators: `O7`, `O6(u, span)`, `O1`,
  `O5(u)`, `Init`, `Next`, `Spec`, `O4`,
  `O3`, `O2`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
