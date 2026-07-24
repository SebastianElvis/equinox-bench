# Natural-language formalization task

## Model

Model level 2 of a distributed scheduler's object lifecycle. `Object` is a
denumerable set, replaced by three finite identifiers in the supplied
evaluation. This level refines the base model by splitting abstract
finalization into completed and aborted outcomes.

The allowed states are `OBJECT_UNKNOWN`, `OBJECT_REGISTERED`,
`OBJECT_COMPLETED`, and `OBJECT_ABORTED`.

## State

Use exact variables `objectState` and `objectTargets`. The first maps each
object to one allowed state. The second is a subset of `Object`. Initially all
objects are unknown and no object is targeted. Expose `vars` and the derived
sets `UnknownObject`, `RegisteredObject`, `CompletedObject`, and
`AbortedObject`.

## Communication

There are no explicit messages. Targeting is an abstract user request. Each
operation atomically changes a nonempty object set.

## Transitions

`RegisterObjects(O)` changes unknown objects to registered. `TargetObjects(O)`
adds registered, completed, or aborted objects to the target set.
`UntargetObjects(O)` removes current targets. `CompleteObjects(O)` changes
registered objects to completed. `AbortObjects(O)` changes registered objects
to aborted. Preserve variables and object entries outside each action's
update.

`Terminating` is unchanged and is enabled when every target is completed or
aborted. `Next` permits one operation for some subset of `Object`, or
`Terminating`.

## Faults

Abort is an explicit final outcome, not a crash transition. Do not add retries,
deletion, purge, messages, or object contents.

## Fairness

For every object, weakly fair both singleton completion and singleton abort
while the object is targeted. `Spec` combines `Init`, the stuttering form of
`Next`, and this fairness condition.

## Properties

`TypeOk` checks the two variable types. `PermanentFinalization` says completed
and aborted states are each permanent.

Define `objectStateBar` by projecting both completed and aborted to the base
model's finalized state and leaving all other states unchanged. The target set
is unchanged by the projection. `RefineObjectProcessing1` requires the
projected behavior to satisfy the exact level-1 specification.

## Observable Interface

Expose constant `Object`; variables `objectState` and `objectTargets`;
operators `vars`, `OP2Assumptions`, `TypeOk`, `Init`, `RegisterObjects(O)`,
`TargetObjects(O)`, `UntargetObjects(O)`, `CompleteObjects(O)`,
`AbortObjects(O)`, `Terminating`, `Next`, `Fairness`, `Spec`,
`PermanentFinalization`, `objectStateBar`, and `RefineObjectProcessing1`; and
the state and derived-set names described above.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Preserve the exact
observable names, action parameters, and refinement behavior. Auxiliary
definitions must not change visible behavior.

## Source record
Grounded in the pinned [ArmoniK object-processing level 2 model](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/ObjectProcessing2.tla),
[finite TLC configuration](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/ObjectProcessing2.cfg),
and [level-1 theorem interface](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/ObjectProcessing1Theorems.tla).
