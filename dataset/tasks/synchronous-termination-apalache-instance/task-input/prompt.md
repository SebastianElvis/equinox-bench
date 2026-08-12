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

Expose exactly these required names and signatures.

- Constants: `N`
- Variables: `V1`, `V2`
- Actions: `A1`, `A2(i)`, `A3(i, j)`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `O5`, `O6`, `Spec`

## Deliverables

Write executable `Solution.tla` compatible with the finite wrapper.
