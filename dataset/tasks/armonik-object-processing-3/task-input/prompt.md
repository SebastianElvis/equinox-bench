# Natural-language formalization task

## Model

Model level 3 of a distributed scheduler's object lifecycle. `Object` is a
denumerable set, replaced by three finite identifiers in the supplied
evaluation. This level adds purge and delete behavior to level 2.

The allowed object states are `O13`, `O12`,
`O9`, `O8`, and `O11`.

## State

Use exact variables `V2`, `V3`, and `V1`.
`V2` maps every object to one allowed state. The other two variables
are subsets of `Object`. Initially all objects are unknown and both sets are
empty. Expose the derived sets `O24`, `O21`,
`O2`, `O1`, and `O19`.

## Communication

There are no messages. Targeting is a user request, purging frees data while
retaining metadata, and deletion removes metadata. Each operation acts
atomically on a nonempty object set.

## Transitions

`A5(O)` changes unknown objects to registered. `A6(O)`
adds nondeleted registered, completed, or aborted objects to the target set.
`A8(O)` removes nondeleted current targets. `A2(O)`
and `A1(O)` give nondeleted registered objects their respective
terminal data outcomes.

`A4(O)` changes completed objects to purged. `A3(O)` adds
registered, aborted, or purged objects to `V1`; it must reject any
registered object that is also targeted. Deletion does not reset lifecycle
state or target membership.

`A7` is unchanged and is enabled when every target is completed,
aborted, or purged. `Next` permits one operation for a subset of `Object`, or
`A7`.

## Faults

Abort is a final no-data outcome. Do not add crashes, retries, restoration,
messages, or deletion of completed data without a preceding purge.

## Fairness

For each object, weakly fair singleton completion and singleton abort while it
is targeted. Do not add fairness for purge or delete. `Spec` combines `Init`,
the stuttering form of `Next`, and this fairness condition.

## Properties

`O23` checks all variable types. `O5` says a deleted object is
not unknown. `O22` protects targeted registered
objects. `O3` allows deletion only in registered, aborted, or
purged states and excludes completed objects. `O17` and
`O18` make those outcomes permanent. `O4` says
that a deleted object's lifecycle state and target membership do not change.

Define `O25` by projecting purged to completed and leaving other
states unchanged. `O20` requires the projected behavior to
satisfy the exact level-2 specification.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Object`
- Variables: `V1`, `V2`, `V3`
- Actions: `A1(O)`, `A2(O)`, `A3(O)`, `A4(O)`, `A5(O)`, `A6(O)`, `A7`, `A8(O)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14`, `O15`, `O16`, `O17`, `O18`, `O19`, `O2`, `O20`, `O21`, `O22`, `O23`, `O24`, `O25`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9`, `Spec`

## Deliverables

Write executable `Solution.tla` in direct TLA+. Preserve exact
observable names, action parameters, and refinement behavior. Auxiliary
definitions must not change visible behavior.
