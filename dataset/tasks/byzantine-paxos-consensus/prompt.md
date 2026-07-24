# Natural-language formalization task

## Model

Specify the abstract consensus object used as the refinement target of the
pinned Byzantine Paxos development. `Value` is the set of values eligible to
be chosen. The object abstracts away proposals, learners, acceptors, and
faults, retaining only the consensus decision.

## State

`chosen` is the set of values chosen so far. Initially it is empty.

## Communication

There is no communication at this abstraction level.

## Transitions

While no value is chosen, `Next` nondeterministically chooses one member of
`Value` and makes `chosen` its singleton. Once chosen, the value cannot change.
Stuttering is allowed.

## Faults

Faults belong to implementations refining this object and are not represented
in the abstract state.

## Fairness

`Spec` is safety-only. `LiveSpec` adds weak fairness of `Next`, and under the
assumption that `Value` is nonempty it eventually chooses a value.

## Properties

`TypeOK` requires a finite subset of `Value`; `Inv` additionally limits its
cardinality to one. `Success` says a value is eventually chosen.

## Observable Interface

- Constants: `Value`
- Variables: `chosen`
- Required operators: `Init, Next, Spec, TypeOK, Inv, LiveSpec, Success`

Names are exact.

## Deliverables

Write an executable `Solution.tla` module implementing this abstract object.

## Source record
- https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/Consensus.tla
- https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/README.md
