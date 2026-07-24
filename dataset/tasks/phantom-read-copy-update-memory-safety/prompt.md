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

`Sections`, `Operations`, and `Threads` contain those records. `pc` is the
control map for section-destructor and worker processes.
`ThreadOperationId` is each worker's selected operation id or empty.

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

- `SectionDestructor(self)` waits until no operation names the section, then
  marks it complete. `SectionRemoveThreadReferences(self)` repeatedly clears
  thread-local hard references into that section and finally clears the
  section reference. `SectionEnd(self)` asserts that no hard reference remains.
- `ThreadLoop(self)` nondeterministically starts an operation on an incomplete
  section, selects one of its own operations for refresh or write, checks that
  its soft reference is readable, ends an operation, or terminates when it owns
  no operations.
- `ThreadRefreshOperation(self)` compares the local and section soft values.
  When they differ, `ThreadRefreshConvertOperationToHardReference(self)`
  converts every same-thread operation using the old local soft value to the
  old hard value, one at a time; `ThreadRefreshUpdateThreadLocal(self)` then
  copies the section reference locally.
- `ThreadRefreshUpdateOperation(self)` gives the selected operation an empty
  hard reference and the thread-local soft value, then clears the selection.
- `ThreadWriteOperation(self)` creates a value identifying the selected
  section and operation and stores it as both soft and hard references.
  `ThreadWriteUpdateSection(self)` publishes that reference to the section and
  clears the selection.
- `ThreadEnd(self)` reaches Done. `Terminating` permits stuttering only when all
  processes are Done.

## Faults

There are no crashes, weak-memory effects, allocation failures, or identifier
reuse beyond the bounded operation slots. Safety violations are represented by
failed read/destructor assertions.

## Fairness

No fairness condition is imposed by `Spec`.

## Properties

`CanRead(value)` admits the empty value or a nonempty value having at least one
hard reference while its section is incomplete. Section destruction asserts
that all hard references are gone. `TypeOk` checks section, operation, and
thread records. `Termination` says all processes eventually reach Done.

## Observable Interface

Expose exactly:

- Constants: `SectionCount`, `OperationCount`, `ThreadCount`
- Variables: `Sections`, `Operations`, `Threads`, `pc`,
  `ThreadOperationId`
- Actions: `SectionDestructor(self)`, `SectionRemoveThreadReferences(self)`,
  `SectionEnd(self)`, `ThreadLoop(self)`, `ThreadRefreshOperation(self)`,
  `ThreadRefreshConvertOperationToHardReference(self)`,
  `ThreadRefreshUpdateThreadLocal(self)`,
  `ThreadRefreshUpdateOperation(self)`, `ThreadWriteOperation(self)`,
  `ThreadWriteUpdateSection(self)`, `ThreadEnd(self)`, `section(self)`,
  `thread(self)`, `Terminating`
- Operators: `EmptyId`, `EmptyValue`, `SectionId`, `OperationId`, `ThreadId`,
  `EmptyReference`, `EmptyOperation`, `CanRead(value)`, `Init`, `Next`, `Spec`,
  `Termination`, `TypeOk`, `ProcSet`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases Phantom.Coroutines' pinned
[RCU memory-safety model](https://github.com/JoshuaRowePhantom/Phantom.Coroutines/blob/d2cb5da4abd55d360c619928fd5704bf74ca3325/Tla/ReadCopyUpdate/ReadCopyUpdate_MemorySafety.tla),
[checker module](https://github.com/JoshuaRowePhantom/Phantom.Coroutines/blob/d2cb5da4abd55d360c619928fd5704bf74ca3325/Tla/ReadCopyUpdate/MCReadCopyUpdate_MemorySafety.tla),
and [RCU documentation](https://github.com/JoshuaRowePhantom/Phantom.Coroutines/blob/d2cb5da4abd55d360c619928fd5704bf74ca3325/Documentation/read_copy_update.md).
