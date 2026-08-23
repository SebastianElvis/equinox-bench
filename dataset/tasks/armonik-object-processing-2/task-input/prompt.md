# Natural-language formalization task

## Model

Model level 2 of a distributed scheduler's object lifecycle. `Object` is a
denumerable set, replaced by three finite identifiers in the supplied
evaluation. This level refines the base model by splitting abstract
finalization into completed and aborted outcomes.

The allowed states are `O10`, `O9`,
`O6`, and `O5`.

## State

Use exact variables `V1` and `V2`. The first maps each
object to one allowed state. The second is a subset of `Object`. Initially all
objects are unknown and no object is targeted. Expose the derived sets `O19`,
`O17`, `O2`, and
`O1`.

## Communication

There are no explicit messages. Targeting is an abstract user request. Each
operation atomically changes a nonempty object set.

## Transitions

`A3(O)` changes unknown objects to registered. `A4(O)`
adds registered, completed, or aborted objects to the target set.
`A6(O)` removes current targets. `A2(O)` changes
registered objects to completed. `A1(O)` changes registered objects
to aborted. Preserve variables and object entries outside each action's
update.

`A5` is unchanged and is enabled when every target is completed or
aborted. `Next` permits one operation for some subset of `Object`, or
`A5`.

## Faults

Abort is an explicit final outcome, not a crash transition. Do not add retries,
deletion, purge, messages, or object contents.

## Fairness

For every object, weakly fair both singleton completion and singleton abort
while the object is targeted. `Spec` combines `Init`, the stuttering form of
`Next`, and this fairness condition.

## Properties

`O18` checks the two variable types. `O14` says completed
and aborted states are each permanent.

Define `O20` by projecting both completed and aborted to the base
model's finalized state and leaving all other states unchanged. The target set
is unchanged by the projection. `O16` requires the
projected behavior to satisfy the exact level-1 specification.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Object`
- Variables: `V1`, `V2`
- Actions: `A1(O)`, `A2(O)`, `A3(O)`, `A4(O)`, `A5`, `A6(O)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14`, `O15`, `O16`, `O17`, `O18`, `O19`, `O2`, `O20`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9`, `Spec`

## Deliverables

Write executable `Solution.tla` in direct TLA+. Preserve the exact
observable names, action parameters, and refinement behavior. Auxiliary
definitions must not change visible behavior.
