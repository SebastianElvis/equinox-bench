# Natural-language formalization task

## Model

Model data-page allocation, reader pinning, deferred reclamation, and
post-crash allocator rebuild beneath a B+tree. `Key`, `LBA`, and `Reader` are
finite sets. `MaxTxn` bounds commits, `MaxSnapshots` bounds live readers, and
`NONE` denotes no address.

## State

`root` maps each key to an address or `NONE`; `cur_txn` is the commit counter.
`snapshots` contains published reader records and `registering` contains
not-yet-published reader records. Each record has a distinct reader identity,
captured transaction, and captured root view. `pending` holds retired,
still-pinned addresses. `inUse` and `free` partition allocator addresses.
`wfAlloc` holds fresh addresses reserved by writes that fail before commit.
`just_rebuilt` identifies the state immediately following recovery.

Initially the root is empty, the counter is 1, all reader and retirement sets
are empty, every address is free, and `just_rebuilt` is false.

## Shared-memory interaction

Readers pin every address visible through their captured view before
publication. Writers allocate fresh addresses, atomically publish a new root,
then retire the replaced address. The ephemeral allocator bitmap is rebuilt
from reachable addresses after a crash.

## Transitions

- `Write(k)` allocates a free address, commits it as the new mapping for `k`,
  and increments `cur_txn`. An old mapping is immediately freed only when its
  pin count is zero; otherwise it enters `pending`.
- `DrainPendingFree` frees all pending addresses whose current pin count is
  zero.
- `WriteFailAlloc` reserves a free address into `wfAlloc` without changing the
  root. `WriteFailFree` returns one such reservation.
- `Evict(k)` removes an unpinned mapped address from the root, frees it, and
  increments the commit counter.
- `AliveRegister` chooses an unused reader identity, captures the current root
  and transaction, and establishes its pin before publication.
- `Publish` moves one registering record to `snapshots`.
- `DropSnapshot` removes one published reader without directly draining
  pending frees.
- `Rebuild` discards all volatile readers, pending entries, and failed-write
  reservations; it marks exactly the addresses reachable from `root` in use
  and every other address free.

## Faults

Failed writes may reserve and later free an unpublished address. A crash loses
all ephemeral allocator and reader state but preserves the committed root.
There are no torn pages or root corruption in this abstraction.

## Fairness

No fairness condition is imposed.

## Properties

`NoUseAfterFree` protects every address visible to registering or published
readers. `Conservation` requires `inUse` and `free` to be a disjoint partition.
`CommitBeforeFree` keeps every current root address in use and outside
`pending`. `RebuildSoundness` precisely characterizes the rebuilt bitmap.
`AliveBeforePublish` checks publication ordering. `WriteFailIsolation`
separates failed reservations from committed and pending state.

## Observable Interface

Expose exactly:

- Constants: `Key`, `LBA`, `Reader`, `MaxTxn`, `MaxSnapshots`, `NONE`
- Variables: `root`, `cur_txn`, `snapshots`, `registering`, `pending`,
  `inUse`, `free`, `wfAlloc`, `just_rebuilt`
- Actions: `Write(k)`, `DrainPendingFree`, `WriteFailAlloc`, `WriteFailFree`,
  `Evict(k)`, `AliveRegister`, `Publish`, `DropSnapshot`, `Rebuild`
- Operators: `Init`, `Next`, `Spec`, `NoUseAfterFree`, `Conservation`,
  `CommitBeforeFree`, `RebuildSoundness`, `AliveBeforePublish`,
  `WriteFailIsolation`, `StateConstraint`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned Azure unbounded-storage
[engine reclamation model](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/engine-reclamation/EngineReclamation.tla)
and its [storage model documentation](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/README.md).
