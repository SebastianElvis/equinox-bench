# Natural-language formalization task

## Model

Model level 3 of a distributed scheduler's object lifecycle. `Object` is a
denumerable set, replaced by three finite identifiers in the supplied
evaluation. This level adds purge and delete behavior to level 2.

The allowed object states are `OBJECT_UNKNOWN`, `OBJECT_REGISTERED`,
`OBJECT_COMPLETED`, `OBJECT_ABORTED`, and `OBJECT_PURGED`.

## State

Use exact variables `objectState`, `objectTargets`, and `objectDeleted`.
`objectState` maps every object to one allowed state. The other two variables
are subsets of `Object`. Initially all objects are unknown and both sets are
empty. Expose `vars` and the derived sets `UnknownObject`, `RegisteredObject`,
`CompletedObject`, `AbortedObject`, and `PurgedObject`.

## Communication

There are no messages. Targeting is a user request, purging frees data while
retaining metadata, and deletion removes metadata. Each operation acts
atomically on a nonempty object set.

## Transitions

`RegisterObjects(O)` changes unknown objects to registered. `TargetObjects(O)`
adds nondeleted registered, completed, or aborted objects to the target set.
`UntargetObjects(O)` removes nondeleted current targets. `CompleteObjects(O)`
and `AbortObjects(O)` give nondeleted registered objects their respective
terminal data outcomes.

`PurgeObjects(O)` changes completed objects to purged. `DeleteObjects(O)` adds
registered, aborted, or purged objects to `objectDeleted`; it must reject any
registered object that is also targeted. Deletion does not reset lifecycle
state or target membership.

`Terminating` is unchanged and is enabled when every target is completed,
aborted, or purged. `Next` permits one operation for a subset of `Object`, or
`Terminating`.

## Faults

Abort is a final no-data outcome. Do not add crashes, retries, restoration,
messages, or deletion of completed data without a preceding purge.

## Fairness

For each object, weakly fair singleton completion and singleton abort while it
is targeted. Do not add fairness for purge or delete. `Spec` combines `Init`,
the stuttering form of `Next`, and this fairness condition.

## Properties

`TypeOk` checks all variable types. `DeletionValidity` says a deleted object is
not unknown. `RegisteredTargetsUndeleted` protects targeted registered
objects. `DeletionNoData` allows deletion only in registered, aborted, or
purged states and excludes completed objects. `PermanentDeletion` and
`PermanentPurgation` make those outcomes permanent. `DeletionQuiescence` says
that a deleted object's lifecycle state and target membership do not change.

Define `objectStateBar` by projecting purged to completed and leaving other
states unchanged. `RefineObjectProcessing2` requires the projected behavior to
satisfy the exact level-2 specification.

## Observable Interface

Expose constant `Object`; variables `objectState`, `objectTargets`, and
`objectDeleted`; operators `vars`, `OP3Assumptions`, `TypeOk`, `Init`,
`RegisterObjects(O)`, `TargetObjects(O)`, `UntargetObjects(O)`,
`CompleteObjects(O)`, `AbortObjects(O)`, `PurgeObjects(O)`, `DeleteObjects(O)`,
`Terminating`, `Next`, `Fairness`, `Spec`, `DeletionValidity`,
`RegisteredTargetsUndeleted`, `DeletionNoData`, `PermanentDeletion`,
`PermanentPurgation`, `DeletionQuiescence`, `objectStateBar`, and
`RefineObjectProcessing2`; and the state and derived-set names above.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Preserve exact
observable names, action parameters, and refinement behavior. Auxiliary
definitions must not change visible behavior.

## Source record
Grounded in the pinned [ArmoniK object-processing level 3 model](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/ObjectProcessing3.tla),
[finite TLC configuration](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/ObjectProcessing3.cfg),
and [level-2 theorem interface](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/ObjectProcessing2Theorems.tla).
