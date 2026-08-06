# Natural-language formalization task

## Model

Model synchronous termination abstraction on `N` ring nodes. Active nodes
may terminate or atomically wake any node; detection is explicit.

## State

`V1` is Boolean per node and `V2` is Boolean. Initially
activity is arbitrary and detection is false or already valid.

## Communication

Application communication is an atomic wakeup, with no explicit channel.

## Transitions

Active nodes terminate or wake a target. When all are inactive,
`A1` sets detection. `Next` combines these actions.

## Faults

No faults.

## Fairness

Weak fairness applies only to detection.

## Properties

Expose `O5`, `O4`, `O3`, and `O1`.

## Observable Interface

Expose exactly:

- Constant: `N`
- Variables: `V1`, `V2`
- Operators: `Init`, `Next`, `Spec`, `O5`, `O4`, `O3`,
  `O1`

The supplied Apalache wrapper provides type annotations and instantiates the
same operators; it does not add a separately named observable operator.

## Deliverables

Write executable `Solution.tla` compatible with the finite wrapper.
