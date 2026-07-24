# Natural-language formalization task

## Model

Model one target file and one temporary file during an atomic replacement.
Use four distinct constant values named `Old`, `New`, `Partial`, and
`NoneVal`. `Old` and `New` are committed file versions, `Partial` is an
unfinished temporary write, and `NoneVal` means no file value or no read.

## State

Use the exact variables `target`, `tmp`, `success`, and `readResult`.

Initially, the target contains `Old`, the temporary file and read result are
`NoneVal`, and replacement has not succeeded. `success` records whether the
completed temporary file has replaced the target. `readResult` records the
value returned by the latest read.

## Shared-memory interaction

The target is the shared persistent object observed by readers. The writer
builds data in `tmp` and exposes it only through the atomic replacement step.
Each transition is one abstract atomic step. A reader does not inspect the
temporary file.

## Transitions

`WriteTmpPartial` may change an absent temporary file to `Partial`.
`WriteTmpComplete` may change an absent or partial temporary file to `New`.

`ReplaceTarget` is enabled only when the temporary file contains `New`. It
sets the target to `New`, removes the temporary file, and records successful
replacement.

`Read` copies the current target value into `readResult`. `Crash` removes the
temporary file and leaves the target, success flag, and read result unchanged.
`Next` allows exactly these five actions.

## Faults

A crash may occur at any time. It discards unfinished or completed temporary
data that has not yet replaced the target. It does not roll back a completed
replacement and does not damage the target.

## Fairness

No fairness condition is required. The behavior allows stuttering, so an
enabled write, replacement, read, or crash may remain unchosen forever.

## Properties

`TypeInvariant` keeps both file values in the set named `Values`, keeps
`success` Boolean, and keeps the read result in `Values`.

`NoPartialTarget` says the committed target is never `Partial`.
`ReadReturnsCommittedVersion` says a read result is only `NoneVal`, `Old`, or
`New`, never `Partial`.

## Observable Interface

Expose constants `Old`, `New`, `Partial`, and `NoneVal`; variables `target`,
`tmp`, `success`, and `readResult`; and operators `Values`, `Init`,
`WriteTmpPartial`, `WriteTmpComplete`, `ReplaceTarget`, `Read`, `Crash`,
`Next`, `Spec`, `TypeInvariant`, `NoPartialTarget`, and
`ReadReturnsCommittedVersion`.

## Deliverables

Write an executable `Solution.tla` module in direct TLA+ or PlusCal. Preserve
all observable names above. Auxiliary state is allowed only if it does not
change the visible behavior.

## Source record
This task is grounded in the pinned upstream [TLA+ model](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/SafeAtomicSmoke.tla),
[TLC configuration](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/SafeAtomicSmoke.cfg),
and [formal-model documentation](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/README.md).
