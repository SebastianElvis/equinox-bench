# Natural-language formalization task

## Model

Model memory safety for bounded read-copy-update sections. `SectionCount`,
`OperationCount`, and `ThreadCount` determine record-valued section,
operation, and thread identifier sets. An empty identifier and empty value are
distinguished records.

A reference has a soft value and a hard value. Its hard value is either empty
or equal to its soft value. A section has a completion flag and reference; an
operation has a section, owning thread, and reference; a thread has a local
reference.

## State

`V2`, `V1`, and `V4` contain those records. `V5` is the
control map for section-destructor and worker processes.
`V3` is each worker's selected operation id or empty.

Use these exact record shapes:

- A section identifier is a record with the single field `"SectionId"`. The
  field holds a number from 1 to `SectionCount`.
- An operation identifier is a record with the single field `"Operation"`.
  The field holds a number from 1 to `OperationCount`.
- A thread identifier is a record with the single field `"Thread"`. The field
  holds a number from 1 to `ThreadCount`.
- The empty identifier is a record with the single field `"Empty"`, which
  holds `TRUE`.
- A value is a record with fields `"Section"` and `"Operation"`. The
  `"Section"` field holds a section identifier or the empty identifier. The
  `"Operation"` field holds an operation identifier or the empty identifier.
  The empty value has the empty identifier in both fields.
- A reference is a record with fields `"SoftReference"` and
  `"HardReference"`. Each field holds a value. The empty reference has the
  empty value in both fields.
- `V2` maps each section identifier to a record with fields `"Complete"` (the
  Boolean completion flag) and `"Reference"` (the section reference).
- `V1` maps each operation identifier to a record with fields `"Section"`
  (the section identifier), `"Thread"` (the owning thread identifier), and
  `"Reference"` (the operation reference). An empty operation has the empty
  identifier in `"Section"` and `"Thread"` and the empty reference in
  `"Reference"`.
- `V4` maps each thread identifier to a record with the single field
  `"Reference"` (the thread-local reference).
- `V3` maps each thread identifier to an operation identifier or the empty
  identifier.
- `V5` maps each section identifier and each thread identifier to a control
  label string.

A section process uses these labels:

- `"SectionDestructor"`: wait until no operation names the section, then mark
  it complete.
- `"SectionRemoveThreadReferences"`: clear one thread-local reference into
  the section in each step. When none remains, clear the section reference.
- `"SectionEnd"`: assert that no hard reference remains.
- `"Done"`: the process is finished.

A worker process uses these labels:

- `"ThreadLoop"`: the worker loop. Starting an operation selects it and goes
  to `"ThreadRefreshOperation"`.
- `"ThreadRefreshOperation"`: compare the local soft value with the section
  soft value.
- `"ThreadRefreshConvertOperationToHardReference"`: convert one same-thread
  operation in each step.
- `"ThreadRefreshUpdateThreadLocal"`: copy the section reference to the local
  state.
- `"ThreadRefreshUpdateOperation"`: the operation-refresh update.
- `"ThreadWriteOperation"`: the operation write.
- `"ThreadWriteUpdateSection"`: the publication step.
- `"ThreadEnd"`: the worker-end step.
- `"Done"`: the process is finished.

Initially every section is incomplete with an empty reference, every operation
is empty, every thread reference and selected operation is empty, section
processes begin destruction, and worker processes begin their loop.

## Shared-memory interaction

An operation may begin only in an unused operation slot and an incomplete
section. A worker caches a section reference locally and may refresh operation
references from it. Hard references count as ownership preventing destruction;
soft references are readable only while some hard reference keeps the value
alive and its section remains incomplete.

## Transitions

- A section destructor waits until no operation names its section. It then
  marks the section complete. The destructor repeatedly clears thread-local
  hard references into that section. It finally clears the section reference
  and asserts that no hard reference remains.
- A worker loop nondeterministically starts an operation on an incomplete
  section. It can select one of its own operations for refresh or write. It can
  also check that its soft reference is readable, end an operation, or
  terminate when it owns no operations.
- A refresh compares the worker's local soft value with the section soft value.
  When they differ, the worker converts each same-thread operation that uses
  the old local soft value to the old hard value, one at a time. The worker
  then copies the section reference to its local state.
- An operation-refresh update gives the selected operation an empty hard
  reference and the thread-local soft value. It then clears the selection.
- An operation write creates a value that identifies the selected section and
  operation. It stores that value as both a soft reference and a hard
  reference. A later publication step copies that reference to the section and
  clears the selection.
- A worker-end step reaches Done. The termination step permits stuttering only
  when all processes are Done.

## Faults

There are no crashes, weak-memory effects, allocation failures, or identifier
reuse beyond the bounded operation slots. Safety violations are represented by
failed read/destructor assertions.

## Fairness

The behavior specification imposes no fairness condition.

## Properties

The read-safety predicate admits the empty value. It also admits a nonempty
value that has at least one hard reference while its section is incomplete.
Section destruction asserts that all hard references are gone. The type
invariant checks the section, operation, and thread records. The termination
property says that all processes eventually reach Done.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `OperationCount`, `SectionCount`, `ThreadCount`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`
- Actions: none
- Operators: `Init`, `Next`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
