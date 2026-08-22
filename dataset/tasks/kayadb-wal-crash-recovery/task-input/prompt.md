# Natural-language formalization task

## Model

Model a bounded write-ahead log containing records numbered consecutively from
1. `MaxRecords` is the maximum record number and maximum log length. The log
has a volatile suffix and a durable prefix. A client may append records, make
the current prefix durable and acknowledge it, or crash and recover.

## State

`V2` is the sequence of appended record numbers. `V5` is the length of
its durable prefix. `V1` is the set of acknowledged record numbers.
`V4` is the sequence reconstructed after a crash. `V3` is either
`"running"` or `"recovered"`.

Initially the two sequences and `V1` are empty, `V5` is zero, and the
phase is running.

## Shared-memory interaction

The model abstracts a single WAL writer and recovery procedure. Appending
changes volatile state only. Fsync atomically advances durability and
acknowledgement. Recovery reads the durable prefix.

## Transitions

- `A1` is enabled while running and below the bound. It appends the
  next consecutive record, whose number is one greater than the old length.
- `A3` is enabled while running when the log has an unstable suffix.
  It makes the entire current log durable and acknowledges exactly all record
  numbers through the new durable length.
- `A2` is enabled while running. It copies exactly the durable prefix
  into `V4` and changes the phase to recovered.

`Next` is exactly the disjunction of those three actions. `Spec` permits
stuttering.

## Faults

The only fault is a crash. It loses the volatile suffix but introduces no torn
records, corruption, reordering, checksum failure, or segment rotation.

## Fairness

No fairness condition is imposed.

## Properties

`O5` checks the bounds and types. `O4` says every
acknowledged record is present after recovery. `O2` says
the recovered log is exactly the durable prefix. `O1`
forbids recovery of a record beyond `V5`. `O3` says the
durable length never exceeds the volatile log length.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `MaxRecords`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`
- Actions: `A1`, `A2`, `A3`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `O5`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+. Auxiliary
state and helpers are allowed, but the required observable behavior and names
must be preserved.
