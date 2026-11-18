# Natural-language formalization task

## Model

Model data-page allocation, reader pinning, deferred reclamation, and
post-crash allocator rebuild beneath a B+tree. `Key`, `LBA`, and `Reader` are
finite sets. `MaxTxn` bounds commits, `MaxSnapshots` bounds live readers, and
`NONE` denotes no address.

## State

`V7` maps each key to an address or `NONE`; `V1` is the commit counter.
`V8` contains published reader records and `V6` contains
not-yet-published reader records. Each record in `V8` and `V6` is a record
with fields `"rid"`, `"txn"`, and `"view"`. The `"rid"` field holds a distinct
reader identity from `Reader`. The `"txn"` field holds the value of `V1` when
the reader registers. The `"view"` field holds a copy of the `V7` mapping when
the reader registers. `V5` holds retired,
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
separates failed reservations from committed and pending state. `O6` is the
union of registering and published readers. `O2` and `O13` are their used
transaction and reader-identity sets. `O9(r)` returns the nonempty addresses
in root view `r`. `O8(lba)` counts live reader views that contain `lba`.
`O5` is the subset of `V5` with zero pins. `O11` bounds `V1` by
`MaxTxn + 1`. `O12` is the union of all permutations of `Key`, `LBA`, and
`Reader`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Key`, `LBA`, `MaxSnapshots`, `MaxTxn`, `NONE`, `Reader`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1`, `A2`, `A3`, `A4(k)`, `A5`, `A6`, `A7(k)`, `A8`, `A9`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8(lba)`, `O9(r)`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
