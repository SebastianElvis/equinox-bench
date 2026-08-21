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
Initially every object is unknown and the target set is empty. Expose the
derived sets `O21`, `O18`, and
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

Expose exactly these required names and signatures.

- Constants: `Object`
- Variables: `V1`, `V2`
- Actions: `A1(O)`, `A2(O)`, `A3(O)`, `A4`, `A5(O)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14`, `O15`, `O16`, `O17`, `O18`, `O19`, `O2`, `O20`, `O21`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9`, `Spec`

## Deliverables

Write executable `Solution.tla` in direct TLA+. Preserve the exact
observable names and action parameters. Auxiliary definitions must not change
visible behavior.
