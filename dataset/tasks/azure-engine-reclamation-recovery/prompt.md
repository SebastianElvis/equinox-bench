# Natural-language formalization task

## Model

Model data-page allocation, reader pinning, deferred reclamation, and
post-crash allocator rebuild beneath a B+tree. `Key`, `LBA`, and `Reader` are
finite sets. `MaxTxn` bounds commits, `MaxSnapshots` bounds live readers, and
`NONE` denotes no address.

## State

`V7` maps each key to an address or `NONE`; `V1` is the commit counter.
`V8` contains published reader records and `V6` contains
not-yet-published reader records. Each record has a distinct reader identity,
captured transaction, and captured root view. `V5` holds retired,
still-pinned addresses. `V3` and `V2` partition allocator addresses.
`V9` holds fresh addresses reserved by writes that fail before commit.
`V4` identifies the state immediately following recovery.

Initially the root is empty, the counter is 1, all reader and retirement sets
are empty, every address is free, and `V4` is false.

## Shared-memory interaction

Readers pin every address visible through their captured view before
publication. Writers allocate fresh addresses, atomically publish a new root,
then retire the replaced address. The ephemeral allocator bitmap is rebuilt
from reachable addresses after a crash.

## Transitions

- `A7(k)` allocates a free address, commits it as the new mapping for `k`,
  and increments `V1`. An old mapping is immediately freed only when its
  pin count is zero; otherwise it enters `V5`.
- `A2` frees all pending addresses whose current pin count is
  zero.
- `A8` reserves a free address into `V9` without changing the
  root. `A9` returns one such reservation.
- `A4(k)` removes an unpinned mapped address from the root, frees it, and
  increments the commit counter.
- `A1` chooses an unused reader identity, captures the current root
  and transaction, and establishes its pin before publication.
- `A5` moves one registering record to `V8`.
- `A3` removes one published reader without directly draining
  pending frees.
- `A6` discards all volatile readers, pending entries, and failed-write
  reservations; it marks exactly the addresses reachable from `V7` in use
  and every other address free.

## Faults

Failed writes may reserve and later free an unpublished address. A crash loses
all ephemeral allocator and reader state but preserves the committed root.
There are no torn pages or root corruption in this abstraction.

## Fairness

No fairness condition is imposed.

## Properties

`O7` protects every address visible to registering or published
readers. `O4` requires `V3` and `V2` to be a disjoint partition.
`O3` keeps every current root address in use and outside
`V5`. `O10` precisely characterizes the rebuilt bitmap.
`O1` checks publication ordering. `O14`
separates failed reservations from committed and pending state.

## Observable Interface

Expose exactly:

- Constants: `Key`, `LBA`, `Reader`, `MaxTxn`, `MaxSnapshots`, `NONE`
- Variables: `V7`, `V1`, `V8`, `V6`, `V5`,
  `V3`, `V2`, `V9`, `V4`
- Actions: `A7(k)`, `A2`, `A8`, `A9`,
  `A4(k)`, `A1`, `A5`, `A3`, `A6`
- Operators: `Init`, `Next`, `Spec`, `O7`, `O4`,
  `O3`, `O10`, `O1`,
  `O14`, `O11`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
