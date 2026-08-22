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

`A2(i)` makes active node `i` inactive. It nondeterministically leaves `V2`
unchanged or sets it to whether all nodes are then inactive. `A3(i, j)` lets
active node `i` make node `j` active without changing `V2`. When all nodes
are inactive, `A1` sets `V2` to true. `Next` combines these actions.

## Faults

No faults.

## Fairness

Weak fairness applies only to detection.

## Properties

`O2` is the node set `0..N-1`, and `O6` says that all nodes are inactive.
`O5` checks the state types. `O4` says detected termination implies actual
termination. `O3` says that termination remains true forever. `O1` says
termination leads to detection.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `N`
- Variables: `V1`, `V2`
- Actions: `A1`, `A2(i)`, `A3(i, j)`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `O5`, `O6`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
