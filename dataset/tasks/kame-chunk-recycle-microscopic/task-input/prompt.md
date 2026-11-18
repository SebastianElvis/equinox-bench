# Natural-language formalization task

## Model

Model address-level lookup while chunks are reclaimed and recycled within one
bounded region. `Threads`, `NumUnits`, and `MaxGen` bound participants, units,
and chunk generations. `FreeBeforeLookup` chooses permissive early logical
free versus faithful free-after-lookup. `SinglePayout` optionally forbids two
deallocations of one unit. `Null` is an absent register.

## State

`O7` is the set of units. Units are numbered from 0 through
`NumUnits - 1`. Every per-unit variable is a function on `O7`. Every
per-thread variable is a function on `Threads`.

Per unit, `V4` is a Boolean claim flag. Per unit, `V13` is a Boolean flag
that marks a valid chunk header. Only the base unit of a chunk has `V13`
set to `TRUE`. Per unit, `V2` is the back-offset: the distance from the
unit back to the base unit of its chunk. A base unit has back-offset 0.
The second unit of a two-unit chunk has back-offset 1. Per unit, `V11` is
the allocator identity of the chunk based at that unit. The identity is
the generation number of the chunk, and 0 means no chunk based there.
Per unit, `V3` is the number of units that the chunk based at that unit
spans, and 0 means no chunk based there. `V10` is the next generation
number. Per unit, `V1` holds the generation of the live slot at that
unit, or `Null` if the unit has no live slot.

Per thread, `V12` holds the control label of the thread. A thread at
`"idle"` has no lookup in progress and can allocate, reclaim, or start a
lookup. `A5(t)` moves the thread to `"d_loadback"`. At `"d_loadback"`, the
next step is the back-offset load of `A2(t)`, which moves the thread to
`"d_loadpal"`. At `"d_loadpal"`, the next step is the identity load of
`A3(t)`, which moves the thread to `"d_resolve"`. At `"d_resolve"`, the
next step is the resolution of `A4(t)`, which returns the thread to
`"idle"`.

Per thread, five registers hold the lookup in progress:

- `V9` holds the selected unit.
- `V7` holds the expected generation of the selected slot.
- `V6` holds the loaded back-offset.
- `V5` holds the computed base unit.
- `V8` holds the loaded allocator identity.

`V14` is a Boolean flag. It records that a lookup resolved an address to
a nonzero identity that differs from the expected generation.

Initially, `V4` and `V13` are `FALSE` for every unit. `V2`, `V11`, and
`V3` are 0 for every unit. `V10` is 1. `V1` is `Null` for every unit.
`V12` is `"idle"` for every thread. `V9`, `V7`, `V6`, `V5`, and `V8` are
`Null` for every thread. `V14` is `FALSE`.

## Shared-memory interaction

Allocation claims a one- or two-unit free span and publishes offsets, header,
ready state, and a live slot. Reclaim clears a chunk with no live slot.
Deallocation performs two separate unsynchronized loads: unit back-offset and
then allocator identity at the resulting base. Recycle may occur between them.

## Transitions

Each step changes only the variables that its description names. Every
other variable keeps its value.

`O6(u, span)` holds when `u + span` is at most `NumUnits` and `V4` is
`FALSE` for every unit from `u` through `u + span - 1`. `O1` is the set of
units whose `V11` is not 0. `O5(u)` holds when `V11` of `u` is not 0 and
`V1` of `u` is `Null`.

`A1(t)` needs thread `t` at `"idle"` and `V10` at most `MaxGen`. It
chooses a unit `u` and a span of 1 or 2 such that `O6(u, span)` holds.
For every unit `k` from `u` through `u + span - 1`, it sets `V4` of `k` to
`TRUE` and `V2` of `k` to `k - u`. At the base unit `u` only, it sets
`V11` to the current `V10`, `V3` to the span, `V13` to `TRUE`, and `V1` to
the current `V10`. It then increments `V10` by 1. It does not change `V12`.

`A6(t)` needs thread `t` at `"idle"`. It chooses a unit `u` in `O1` such
that `O5(u)` holds. Let the span be `V3` of `u`. At the base unit `u`
only, it sets `V13` to `FALSE`, `V11` to 0, and `V3` to 0. For every unit
from `u` through `u + span - 1`, it sets `V2` to 0 and `V4` to `FALSE`. It
does not change `V1`, `V10`, or `V12`.

`A5(t)` needs thread `t` at `"idle"`. It chooses a unit `u` whose `V1` is
not `Null`. If `SinglePayout` is `TRUE`, then `V9` of every other thread
must differ from `u`. The step sets `V9` of `t` to `u` and `V7` of `t` to
`V1` of `u`. If `FreeBeforeLookup` is `TRUE`, it sets `V1` of `u` to
`Null`. Otherwise, `V1` keeps its value, and the slot stays live. The
step moves `t` to `"d_loadback"`.

`A2(t)` needs thread `t` at `"d_loadback"`. Let `b` be `V2` of the unit in
`V9` of `t`. The step sets `V6` of `t` to `b` and `V5` of `t` to `V9` of
`t` minus `b`. It moves `t` to `"d_loadpal"`.

`A3(t)` needs thread `t` at `"d_loadpal"`. It sets `V8` of `t` to `V11` of
the unit in `V5` of `t`. It moves `t` to `"d_resolve"`.

`A4(t)` needs thread `t` at `"d_resolve"`. If `V8` of `t` is 0, the lookup
is foreign, and `V14` keeps its value. If `V8` of `t` is not 0 and differs
from `V7` of `t`, the step sets `V14` to `TRUE`. If `V8` of `t` equals `V7`
of `t`, `V14` keeps its value. If `FreeBeforeLookup` is `FALSE`, the step
sets `V1` of the unit in `V9` of `t` to `Null`. If `FreeBeforeLookup` is
`TRUE`, `V1` keeps its value. The step sets `V9`, `V7`, `V6`, `V5`, and
`V8` of `t` to `Null` and returns `t` to `"idle"`.

`Next` is the disjunction of the six actions over every thread in
`Threads`. `Spec` is `Init` and always `[Next]` on all variables, with no
fairness.

## Faults

The permissive variant allows reclaim during lookup and exposes the missing
generation check. The faithful variant keeps the slot live through lookup.
Double payout may be allowed or forbidden. There are no crashes or weak-memory
effects.

## Fairness

No fairness condition is imposed; the model is safety-only.

## Properties

`O4` states that `V14` is `FALSE`.
`O3` states that every unit whose `V1` is not `Null` has `V4` set to
`TRUE` and `V11` not 0.
`O2` states that, for every unit with `V4` set to `TRUE`, the unit number
minus its `V2` is a unit in `O7`.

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
