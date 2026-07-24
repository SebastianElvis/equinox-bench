# Natural-language formalization task

## Model

Model the crash-consistency metadata layer of a copy-on-write B+tree using only
leaf pages. `Key`, `Data`, and `LBA` are finite sets. `MetaSlots` is a
two-element subset of `LBA`; all other addresses are leaf slots. `MaxTxn`
bounds transaction identifiers, and `NONE` is an absent sentinel.

Meta pages have exact schema `[kind |-> "meta", txn |-> t, root |-> r,
ok |-> b]`. Leaf pages have exact schema `[kind |-> "leaf", txn |-> t,
entries |-> e, ok |-> b]`, where `entries` is the total
key-to-value-or-absent map. The Boolean `ok` field is the checksum-valid flag.

## State

`truth` maps each key to every value successfully committed for it. `durable`
maps each address to its platter page or `NONE`. `inflight` is a set of exact
records `[lba |-> l, page |-> p]` for issued, not-yet-durable writes.
`next_txn` is the next transaction number. `loaded_root` is the recovered leaf
address or `NONE`.

Initially history is empty, every address is unwritten, there are no in-flight
writes, the next transaction is 1, and no root is loaded.

## Shared-memory interaction

A successful cache fault creates a new leaf and a toggled meta page. The device
may persist these writes independently and in any order. Boot recovery chooses
validated durable metadata or scans validated leaves.

## Transitions

- `Fault(k, d)` chooses an unused leaf address and the durable meta slot with
  the lowest valid transaction score. It creates a new leaf by updating key
  `k` in the currently loaded entries, creates a meta page pointing to that
  leaf, queues both writes, records `d` in `truth[k]`, and increments the
  transaction number.
- `FlushOne` nondeterministically makes one pending write durable and removes
  it from `inflight`.
- `Crash` independently treats every pending write as clean, torn, or dropped.
  These outcomes are represented by the exact strings `"clean"`, `"torn"`,
  and `"drop"`. Clean and torn writes reach their address, with torn pages
  marked invalid; dropped writes leave old durable contents. It clears
  `inflight` and unloads the root.
- `Recover` requires no loaded root and at least one checksum-valid meta page.
  It loads the root named by a valid meta page having maximal transaction id.
- `Rebuild` applies only when no meta page is valid. It loads the
  checksum-valid leaf with maximal transaction id.

`ReadResult(k)` returns a record whose exact kind string is `"miss"` when no
root is loaded, the root leaf is invalid, or the key is absent; otherwise it
returns a record whose exact kind string is `"hit"` and whose `data` field
contains that leaf value.

## Faults

Crashes independently drop or tear pending page writes. Durable old versions
remain available. Checksums detect every torn page. There is no WAL, fsync
ordering, internal-tree structure, or undetected corruption.

## Fairness

No fairness condition is imposed.

## Properties

`NeverReturnsWrongBytes` requires every reported hit for a key to contain a
value previously committed for that same key. `StateConstraint` bounds the next
transaction number.

## Observable Interface

Expose exactly:

- Constants: `Key`, `Data`, `LBA`, `MetaSlots`, `MaxTxn`, `NONE`
- Variables: `truth`, `durable`, `inflight`, `next_txn`, `loaded_root`
- Actions: `Fault(k, d)`, `FlushOne`, `Crash`, `Recover`, `Rebuild`
- Operators: `Init`, `Next`, `Spec`, `ReadResult(k)`,
  `NeverReturnsWrongBytes`, `StateConstraint`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This task paraphrases the pinned Azure unbounded-storage
[CoW B+tree crash model](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/copy-on-write/CowBtreeCrash.tla)
and its [storage model documentation](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/README.md).
