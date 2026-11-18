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

The units are the integers 0 through `NumUnits` minus 1. `O8` is this set.
Every per-unit variable is a function on `O8`. Every per-thread variable is a
function on `Threads`.

`V2` maps each unit to its base offset. `V12` maps each unit to its epoch.
`V2` and `V12` form the pair-atomic per-unit metadata. At each chunk base,
`V14`, `V3`, and `V4` describe the chunk. `V14` maps each unit to the header
allocator identity. `V3` maps each unit to the header epoch. `V4` maps each
unit to the chunk span. `V13` is each thread's allocation counter. `V1`
ghosts the epoch that owns a live slot at each base. `V15` is the thread
control state. `V15` maps each thread to one of four string values. The
value `"idle"` means that the thread has no deallocation in flight. The value
`"d_loadmeta"` means that the thread waits to snapshot the selected unit's
metadata pair (`A2(t)`). The value `"d_loadpal"` means that the thread waits
to snapshot the base header (`A3(t)`). The value `"d_resolve"` means that the
thread waits to reread the unit epoch and resolve the lookup (`A4(t)`).

For an in-flight deallocation, seven per-thread saved registers hold the
lookup state. `V11` is the selected unit. `V7` is the expected epoch. `V8` is
the loaded offset. `V9` is the loaded unit epoch. `V5` is the computed base.
`V10` is the loaded allocator identity. `V6` is the loaded header epoch.
`V16` records an accepted stale identity.

A released unit has offset 0 in `V2`, epoch `Null` in `V12`, `Null` in `V14`
and `V3`, and span 0 in `V4`. Initially every unit is released, every `V1`
entry is `Null`, every `V13` entry is 1, every `V15` entry is `"idle"`, every
saved register is `Null`, and `V16` is `FALSE`.

## Shared-memory interaction

Allocation atomically publishes a claim's offsets, epoch, base identity, and
span. Deallocation lookup is split across selecting a live unit, atomically
loading its metadata pair, loading the computed base header, and rereading the
unit epoch before resolution. Reclaim and reuse may interleave between those
lookup steps.

## Transitions

Each action changes only the variables that it names. `Next` is the
disjunction of the six actions for some thread `t` in `Threads`.

- `A1(t)` is enabled only when `V15[t]` is `"idle"` and `V13[t]` is at most
  `MaxLocalEpoch` or `AllowWrap` is `TRUE`. It chooses a base unit `u` and a
  span of 1 or 2 such that `u` plus the span is at most `NumUnits` and every
  unit in the span has `V12` entry `Null`. It forms the epoch `<<t, V13[t]>>`.
  For each unit `k` in the span, it sets `V2[k]` to `k - u` and `V12[k]` to
  the new epoch. It sets `V14[u]`, `V3[u]`, and `V1[u]` to the new epoch, and
  it sets `V4[u]` to the span. It sets `V13[t]` to `O5(t)`. `O5(t)` is 1 when
  `V13[t]` is at least `MaxLocalEpoch` and `AllowWrap` is `TRUE`. Otherwise,
  `O5(t)` is `V13[t] + 1`. Without wrap, `V13[t]` can thus reach
  `MaxLocalEpoch + 1`.
- `A6(t)` is enabled only when `V15[t]` is `"idle"`. It chooses a unit `u`
  that satisfies `O6(u)`: `V14[u]` is not `Null` and `V1[u]` is `Null`. Let
  the span be `V4[u]`. It sets `V14[u]` and `V3[u]` to `Null` and `V4[u]` to
  0. For each unit in the span starting at `u`, it sets the `V2` entry to 0
  and the `V12` entry to `Null`. It does not change `V1`.
- `A5(t)` is enabled only when `V15[t]` is `"idle"`. It can select exactly
  the units `u` whose `V1` entry is not `Null`, for any owner. When
  `SinglePayout` is `TRUE`, no other thread may have `V11` equal to `u`. It
  sets `V11[t]` to `u`, sets `V7[t]` to `V12[u]`, sets `V1[u]` to `Null`, and
  sets `V15[t]` to `"d_loadmeta"`.
- `A2(t)` is enabled when `V15[t]` is `"d_loadmeta"`. Let `u` be `V11[t]`. It
  sets `V8[t]` to `V2[u]`, `V9[t]` to `V12[u]`, and `V5[t]` to `u - V2[u]`.
  It sets `V15[t]` to `"d_loadpal"`.
- `A3(t)` is enabled when `V15[t]` is `"d_loadpal"`. Let `b` be `V5[t]`. It
  sets `V10[t]` to `V14[b]` and `V6[t]` to `V3[b]`. It sets `V15[t]` to
  `"d_resolve"`.
- `A4(t)` is enabled when `V15[t]` is `"d_resolve"`. It rereads the current
  `V12` entry of `V11[t]`. If `V9[t]` is `Null`, `V10[t]` is `Null`, or
  `V9[t]` differs from the reread epoch, the lookup is rejected and `V16`
  does not change. Otherwise, if `V9[t]` differs from `V7[t]`, the lookup is
  rejected and `V16` does not change. Otherwise, the action compares the
  current `V3` and `V14` entries at base `V5[t]` with `V7[t]`. If both are
  equal to `V7[t]`, `V16` does not change. If either differs, the action sets
  `V16` to `TRUE`. In every case, the action sets all seven saved registers of
  `t` to `Null` and sets `V15[t]` to `"idle"`.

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

`O1` is the set that contains `Null` and every pair `<<t, c>>` with `t` in
`Threads` and `c` in 1 through `MaxLocalEpoch`. `O7(u, span)` is true when
`u + span` is at most `NumUnits` and every unit from `u` to `u + span - 1`
has `V12` entry `Null`.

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
