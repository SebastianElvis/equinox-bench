# Natural-language formalization task

## Model

Model a target file and a checksum sidecar. Use target-content constants
`Old`, `New`, and `Corrupt`; checksum constants `NoChecksum`, `OldHash`,
`NewHash`, and `WrongHash`; and result constants `NoRead`, `NotChecked`,
`Match`, and `Mismatch`.

The target and checksum update are two separate persistent steps. The target
may therefore contain `New` while the checksum still describes `Old`.

## State

Use the exact variables `V4`, `V1`, `V3`, `V7`,
`V6`, `V5`, `V8`, and
`V2`.

Initially, the target is `Old`, its sidecar is `OldHash`, no read or
verification has happened, and neither write-success flag is true.
`V3` records the latest target read. `V6` and
`V5` record the exact pair used by the latest verification.

Treat all eight variables as one state tuple. Expose the value-domain
operators `O6`, `O2`, `O5`, and `O8`.

## Shared-memory interaction

The target and checksum are shared persistent objects. Reads, verification,
writes, crashes, and corruption are modeled as nondeterministically
interleaved atomic actions. Verification uses the latest recorded target read
and the current sidecar, and snapshots both values during the same action.

## Transitions

`A7` atomically changes the target to `New` and records target
write success. `A6` is enabled only after target write success;
it changes the sidecar to `NewHash` and records sidecar write success.

`A3` is enabled after the target write but before
the sidecar write, while the sidecar is absent or still has the old hash. It
leaves all state unchanged so TLC can explore verification around this crash
window.

`A2` changes the target to `Corrupt` and resets the verification
result to `NotChecked`. `A1` changes the sidecar to `WrongHash`
and also resets the verification result.

`A4` copies the current target into `V3`. `A5`
requires a completed read. It snapshots `V3` and `V1`, then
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

`O7` keeps every state component in its declared finite domain.

`O1` says a `Match` result implies that the
snapshotted target and checksum form one of the two valid pairs.
`O3` says a verified corrupt target must produce
`Mismatch`. `O4` says a snapshotted wrong hash never
produces `Match`.

These properties refer to the snapshotted verification pair, not later live
values that may change after verification.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Corrupt`, `Match`, `Mismatch`, `New`, `NewHash`, `NoChecksum`, `NoRead`, `NotChecked`, `Old`, `OldHash`, `WrongHash`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`
- Actions: `A1`, `A2`, `A3`, `A4`, `A5`, `A6`, `A7`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `Spec`

## Deliverables

Write an executable `Solution.tla` module in direct TLA+. Preserve
all observable names above. Auxiliary state is allowed only if it does not
change the visible behavior.
