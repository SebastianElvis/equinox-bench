# Natural-language formalization task

## Model

Model the base object lifecycle of a distributed scheduler. `Object` is a
denumerable set of object identifiers. The finite evaluation replaces the
denumerability test with a finite-set test and uses three objects.

The allowed states are `OBJECT_UNKNOWN`, `OBJECT_REGISTERED`, and
`OBJECT_FINALIZED`.

## State

Use exact variables `objectState` and `objectTargets`. `objectState` maps every
object to one allowed lifecycle state. `objectTargets` is a subset of `Object`.
Initially every object is unknown and the target set is empty. Expose `vars`
and the derived sets `UnknownObject`, `RegisteredObject`, and
`FinalizedObject`.

## Communication

There are no explicit messages. Targeting represents a user request that an
existing object should become finalized. Each operation atomically handles a
nonempty set of objects.

## Transitions

`RegisterObjects(O)` changes unknown objects to registered. `TargetObjects(O)`
adds registered or already finalized objects to the target set.
`UntargetObjects(O)` removes currently targeted objects. `FinalizeObjects(O)`
changes registered objects to finalized. Every action preserves state not
named by that update.

`Terminating` is an unchanged action enabled when every target is finalized.
`Next` allows one parameterized operation for some subset of `Object`, or the
terminating action.

## Faults

Do not add failures, retries, deletion, crashes, messages, or object contents.
This level abstracts away from whether finalization succeeds or aborts.

## Fairness

For each object, weakly fair the singleton finalization action while that
object is targeted. `Spec` combines `Init`, the stuttering form of `Next`, and
this fairness condition.

## Properties

`TypeOk` checks both variable types. `TargetValidity` says that no unknown
object is targeted. `PermanentFinalization` says finalization is permanent.
`EventualTargetFinalization` says an object that eventually remains targeted
eventually finalizes. `EventualTargetResolution` says every targeted object
eventually finalizes or leaves the target set.

## Observable Interface

Expose constant `Object`; variables `objectState` and `objectTargets`;
operators `vars`, `OP1Assumptions`, `TypeOk`, `Init`, `RegisterObjects(O)`,
`TargetObjects(O)`, `UntargetObjects(O)`, `FinalizeObjects(O)`, `Terminating`,
`Next`, `Fairness`, `Spec`, `TargetValidity`, `PermanentFinalization`,
`EventualTargetFinalization`, and `EventualTargetResolution`; and the state and
derived-set names described above.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Preserve the exact
observable names and action parameters. Auxiliary definitions must not change
visible behavior.

## Source record
Grounded in the pinned [ArmoniK object-processing level 1 model](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/ObjectProcessing1.tla)
and [finite TLC configuration](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/ObjectProcessing1.cfg).
