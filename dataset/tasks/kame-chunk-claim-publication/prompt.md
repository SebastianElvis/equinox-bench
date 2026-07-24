# Natural-language formalization task

## Model

Model two allocator templates claiming contiguous unit runs from one shared
four-unit region. Process `"p2"` claims aligned runs of two units and `"p4"`
claims an aligned run of four. Each unit has a claim owner or `FREE` and a
back-offset used to recover its owning chunk base. `Speculative` selects
whether offsets are published before or only after a successful claim.

## State

`FREE` is exactly the string `"FREE"`. `claim` maps each unit to `"p2"`,
`"p4"`, or `FREE`. `backoff` maps each unit to its distance from a chunk base.
`phase` records each process using exactly the strings `"idle"`, `"scanned"`,
`"wrote"`, `"claimed"`, and `"done"`. `myBase` records its chosen base.

Initially all units are free, offsets and bases are zero, and processes are
idle.

## Shared-memory interaction

Each process scans a possibly stale bitmap view, chooses a fitting aligned run,
then attempts an atomic claim. In the pre-fix protocol it publishes offsets
before the claim and does not undo them after losing. In the post-fix protocol,
a winner publishes ownership and offsets together; once claimed, those entries
are uncontended.

## Transitions

- `ScanChoose(p)` selects a currently free valid run for an idle process and
  records its base.
- `WriteBackoffPre(p)` applies only when `Speculative` is true. It writes all
  offsets in the chosen range and enters wrote before claiming.
- `CasPre(p)` applies to that wrote state. If the range remains free, it claims
  every unit and finishes claimed; otherwise it gives up while retaining the
  speculative offset writes.
- `CasPost(p)` applies when `Speculative` is false. From scanned, success
  atomically writes both owners and offsets and reaches claimed; failure
  reaches done without changing either table.
- `GiveUp(p)` moves an idle process with no currently claimable run to done.
- `Terminating` stutters when every process is claimed or done.

## Faults

There are no crashes or retries. The adversary may stale a scan by scheduling
the other stride between scan and claim. `Speculative = TRUE` exposes the
pre-fix publication race; false is the repaired protocol.

## Fairness

No fairness condition is imposed.

## Properties

`TypeOK` checks every state domain. `NoOverlap` checks ownership values.
`BackoffConsistent` requires each claimed unit's offset to resolve to its
owner's chosen base. `LookupResolvesOwner` states the equivalent property
through `LookupBase(u)`.

## Observable Interface

Expose exactly:

- Constant: `Speculative`
- Variables: `claim`, `backoff`, `phase`, `myBase`
- Actions: `ScanChoose(p)`, `WriteBackoffPre(p)`, `CasPre(p)`, `CasPost(p)`,
  `GiveUp(p)`, `Terminating`
- Operators: `Procs`, `CUof`, `NUnits`, `MaxCU`, `FREE`, `Units`,
  `Range(b, cu)`, `ValidBase(p, b)`, `RangeFree(b, cu)`, `Init`, `Next`,
  `Done`, `Spec`, `TypeOK`, `NoOverlap`, `BackoffConsistent`,
  `LookupBase(u)`, `LookupResolvesOwner`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases KAME's pinned
[chunk-claim publication model](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/tests/tlaplus/ChunkClaim.tla)
and [formal-model report](https://github.com/northriv/KAME/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/kamepoolalloc/tests/tlaplus/README.md).
