# Natural-language formalization task

## Model

Model the base object lifecycle of a distributed scheduler. `Object` is a
denumerable set of object identifiers. The finite evaluation replaces the
denumerability test with a finite-set test and uses three objects.

The allowed states are `O12`, `O11`, and
`O9`.

## State

Use exact variables `V1` and `V2`. `V1` maps every
object to one allowed lifecycle state. `V2` is a subset of `Object`.
Initially every object is unknown and the target set is empty. Expose `vars`
and the derived sets `O21`, `O18`, and
`O6`.

## Communication

There are no explicit messages. Targeting represents a user request that an
existing object should become finalized. Each operation atomically handles a
nonempty set of objects.

## Transitions

`A2(O)` changes unknown objects to registered. `A3(O)`
adds registered or already finalized objects to the target set.
`A5(O)` removes currently targeted objects. `A1(O)`
changes registered objects to finalized. Every action preserves state not
named by that update.

`A4` is an unchanged action enabled when every target is finalized.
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

`O20` checks both variable types. `O19` says that no unknown
object is targeted. `O16` says finalization is permanent.
`O3` says an object that eventually remains targeted
eventually finalizes. `O4` says every targeted object
eventually finalizes or leaves the target set.

## Observable Interface

Expose constant `Object`; variables `V1` and `V2`;
operators `vars`, `OP1Assumptions`, `O20`, `Init`, `A2(O)`,
`A3(O)`, `A5(O)`, `A1(O)`, `A4`,
`Next`, `O5`, `Spec`, `O19`, `O16`,
`O3`, and `O4`; and the state and
derived-set names described above.

## Deliverables

Write executable `Solution.tla` in direct TLA+. Preserve the exact
observable names and action parameters. Auxiliary definitions must not change
visible behavior.
