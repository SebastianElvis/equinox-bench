# Natural-language formalization task

## Model

Model a bounded write-ahead log containing records numbered consecutively from
1. `MaxRecords` is the maximum record number and maximum log length. The log
has a volatile suffix and a durable prefix. A client may append records, make
the current prefix durable and acknowledge it, or crash and recover.

## State

`log` is the sequence of appended record numbers. `stableLen` is the length of
its durable prefix. `acked` is the set of acknowledged record numbers.
`recovered` is the sequence reconstructed after a crash. `phase` is either
`"running"` or `"recovered"`.

Initially the two sequences and `acked` are empty, `stableLen` is zero, and the
phase is running.

## Shared-memory interaction

The model abstracts a single WAL writer and recovery procedure. Appending
changes volatile state only. Fsync atomically advances durability and
acknowledgement. Recovery reads the durable prefix.

## Transitions

- `AppendVolatile` is enabled while running and below the bound. It appends the
  next consecutive record, whose number is one greater than the old length.
- `FsyncAndAck` is enabled while running when the log has an unstable suffix.
  It makes the entire current log durable and acknowledges exactly all record
  numbers through the new durable length.
- `CrashRecover` is enabled while running. It copies exactly the durable prefix
  into `recovered` and changes the phase to recovered.

`Next` is exactly the disjunction of those three actions. `Spec` permits
stuttering.

## Faults

The only fault is a crash. It loses the volatile suffix but introduces no torn
records, corruption, reordering, checksum failure, or segment rotation.

## Fairness

No fairness condition is imposed.

## Properties

`TypeOK` checks the bounds and types. `StrictAckRecovered` says every
acknowledged record is present after recovery. `RecoveredIsDurablePrefix` says
the recovered log is exactly the durable prefix. `RecoveredContainsNoFutureRecord`
forbids recovery of a record beyond `stableLen`. `StableWithinLog` says the
durable length never exceeds the volatile log length.

## Observable Interface

Expose exactly:

- Constant: `MaxRecords`
- Variables: `log`, `stableLen`, `acked`, `recovered`, `phase`
- Actions: `AppendVolatile`, `FsyncAndAck`, `CrashRecover`
- Operators: `Init`, `Next`, `Spec`, `TypeOK`, `StrictAckRecovered`,
  `RecoveredIsDurablePrefix`, `RecoveredContainsNoFutureRecord`,
  `StableWithinLog`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. Auxiliary
state and helpers are allowed, but the required observable behavior and names
must be preserved.

## Source record
This task paraphrases the pinned
[KayaDB WAL crash model](https://github.com/penberg/kayadb/blob/f765a5d08cf7a563e4e92682fca4da4764ada677/spec/specs/wal/WalCrash.tla)
and its [specification notes](https://github.com/penberg/kayadb/blob/f765a5d08cf7a563e4e92682fca4da4764ada677/spec/specs/README.md).
