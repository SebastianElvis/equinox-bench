# Natural-language formalization task

## Model

Specify an abstract consensus object that is a refinement target for a
Byzantine agreement implementation. `Value` is the set of values eligible to
be chosen. The object abstracts away proposals, learners, acceptors, and
faults. It retains only the consensus decision.

## State

`V1` is the set of values chosen so far. Initially it is empty.

## Communication

There is no communication at this abstraction level.

## Transitions

While no value is chosen, `Next` nondeterministically chooses one member of
`Value` and makes `V1` its singleton. Once chosen, the value cannot change.
Stuttering is allowed.

## Faults

Faults belong to implementations refining this object and are not represented
in the abstract state.

## Fairness

`Spec` is safety-only. `O2` adds weak fairness of `Next`, and under the
assumption that `Value` is nonempty it eventually chooses a value.

## Properties

`O4` requires a finite subset of `Value`; `O1` additionally limits its
cardinality to one. `O3` says a value is eventually chosen.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Value`
- Variables: `V1`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `Spec`

## Deliverables

Write an executable `Solution.tla` module implementing this abstract object.
