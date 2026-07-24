# Natural-language formalization task

## Model

Model a target file and a checksum sidecar. Use target-content constants
`Old`, `New`, and `Corrupt`; checksum constants `NoChecksum`, `OldHash`,
`NewHash`, and `WrongHash`; and result constants `NoRead`, `NotChecked`,
`Match`, and `Mismatch`.

The target and checksum update are two separate persistent steps. The target
may therefore contain `New` while the checksum still describes `Old`.

## State

Use the exact variables `target`, `checksum`, `lastRead`, `verifyResult`,
`verifiedTarget`, `verifiedChecksum`, `writeSuccess`, and
`checksumWriteSuccess`.

Initially, the target is `Old`, its sidecar is `OldHash`, no read or
verification has happened, and neither write-success flag is true.
`lastRead` records the latest target read. `verifiedTarget` and
`verifiedChecksum` record the exact pair used by the latest verification.

Expose the grouped state tuple as `vars`. Expose the value-domain operators
`TargetStates`, `ChecksumStates`, `ReadStates`, and `VerifyStates`.

## Shared-memory interaction

The target and checksum are shared persistent objects. Reads, verification,
writes, crashes, and corruption are modeled as nondeterministically
interleaved atomic actions. Verification uses the latest recorded target read
and the current sidecar, and snapshots both values during the same action.

## Transitions

`WriteTargetNew` atomically changes the target to `New` and records target
write success. `WriteChecksumNew` is enabled only after target write success;
it changes the sidecar to `NewHash` and records sidecar write success.

`CrashAfterTargetBeforeChecksum` is enabled after the target write but before
the sidecar write, while the sidecar is absent or still has the old hash. It
leaves all state unchanged so TLC can explore verification around this crash
window.

`CorruptTarget` changes the target to `Corrupt` and resets the verification
result to `NotChecked`. `CorruptChecksum` changes the sidecar to `WrongHash`
and also resets the verification result.

`ReadTarget` copies the current target into `lastRead`. `VerifyChecksum`
requires a completed read. It snapshots `lastRead` and `checksum`, then
returns `Match` only for the pairs `Old` with `OldHash` or `New` with
`NewHash`; every other pair returns `Mismatch`. `Next` allows exactly these
seven actions.

## Faults

The modeled faults are a crash between the target and sidecar writes,
corruption of target contents, and corruption or replacement of the sidecar.
The model does not include hash collisions, filesystem failures, multiple
writers, or rollback of a completed persistent step.

## Fairness

No fairness condition is required. The behavior allows stuttering. In
particular, the crash-window action is an explicit unchanged step.

## Properties

`TypeInvariant` keeps every state component in its declared finite domain.

`ChecksumMatchImpliesHashConsistent` says a `Match` result implies that the
snapshotted target and checksum form one of the two valid pairs.
`CorruptionDetectedAsMismatch` says a verified corrupt target must produce
`Mismatch`. `NoFalseMatchForWrongHash` says a snapshotted wrong hash never
produces `Match`.

These properties refer to the snapshotted verification pair, not later live
values that may change after verification.

## Observable Interface

Expose constants `Old`, `New`, `Corrupt`, `NoChecksum`, `OldHash`, `NewHash`,
`WrongHash`, `NoRead`, `NotChecked`, `Match`, and `Mismatch`. Expose variables
`target`, `checksum`, `lastRead`, `verifyResult`, `verifiedTarget`,
`verifiedChecksum`, `writeSuccess`, and `checksumWriteSuccess`. Expose operators
`TargetStates`, `ChecksumStates`, `ReadStates`, `VerifyStates`,
`vars`, `Init`, `WriteTargetNew`, `WriteChecksumNew`,
`CrashAfterTargetBeforeChecksum`, `CorruptTarget`, `CorruptChecksum`,
`ReadTarget`, `VerifyChecksum`, `Next`, `Spec`, `TypeInvariant`,
`ChecksumMatchImpliesHashConsistent`, `CorruptionDetectedAsMismatch`, and
`NoFalseMatchForWrongHash`.

## Deliverables

Write an executable `Solution.tla` module in direct TLA+ or PlusCal. Preserve
all observable names above. Auxiliary state is allowed only if it does not
change the visible behavior.

## Source record
This task is grounded in the pinned upstream [TLA+ model](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/SafeAtomicChecksum.tla),
[TLC configuration](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/SafeAtomicChecksum.cfg),
and [formal-model documentation](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/README.md).
