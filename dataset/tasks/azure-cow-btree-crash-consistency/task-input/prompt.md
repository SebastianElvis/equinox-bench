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

`V1` maps each key to every value successfully committed for it. `V2`
maps each address to its platter page or `NONE`. `V3` is a set of exact
records `[lba |-> l, page |-> p]` for issued, not-yet-durable writes.
`V4` is the next transaction number. `V5` is the recovered leaf
address or `NONE`.

Initially history is empty, every address is unwritten, there are no in-flight
writes, the next transaction is 1, and no root is loaded.

## Shared-memory interaction

A successful cache fault creates a new leaf and a toggled meta page. The device
may persist these writes independently and in any order. Boot recovery chooses
validated durable metadata or scans validated leaves.

## Transitions

- `A1(k, d)` chooses an unused leaf address and the durable meta slot with
  the lowest valid transaction score. It creates a new leaf by updating key
  `k` in the currently loaded entries, creates a meta page pointing to that
  leaf, queues both writes, records `d` in `V1[k]`, and increments the
  transaction number.
- `A2` nondeterministically makes one pending write durable and removes
  it from `V3`.
- `A3` independently treats every pending write as clean, torn, or dropped.
  These outcomes are represented by the exact strings `"clean"`, `"torn"`,
  and `"drop"`. Clean and torn writes reach their address, with torn pages
  marked invalid; dropped writes leave old durable contents. It clears
  `V3` and unloads the root.
- `A4` requires no loaded root and at least one checksum-valid meta page.
  It loads the root named by a valid meta page having maximal transaction id.
- `A5` applies only when no meta page is valid. It loads the
  checksum-valid leaf with maximal transaction id.

`O1(k)` returns a record whose exact kind string is `"miss"` when no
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

`O2` requires every reported hit for a key to contain a
value previously committed for that same key. `O3` bounds the next
transaction number.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Data`, `Key`, `LBA`, `MaxTxn`, `MetaSlots`, `NONE`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`
- Actions: `A1(k, d)`, `A2`, `A3`, `A4`, `A5`
- Operators: `Init`, `Next`, `O1(k)`, `O2`, `O3`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
