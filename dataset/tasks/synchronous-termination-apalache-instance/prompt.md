# Natural-language formalization task

## Model

Model synchronous termination abstraction on `N` ring nodes. Active nodes
may terminate or atomically wake any node; detection is explicit.

## State

`active` is Boolean per node and `terminationDetected` is Boolean. Initially
activity is arbitrary and detection is false or already valid.

## Communication

Application communication is an atomic wakeup, with no explicit channel.

## Transitions

Active nodes terminate or wake a target. When all are inactive,
`DetectTermination` sets detection. `Next` combines these actions.

## Faults

No faults.

## Fairness

Weak fairness applies only to detection.

## Properties

Expose `TypeOK`, `TDCorrect`, `Quiescence`, and `Liveness`.

## Observable Interface

Expose exactly:

- Constant: `N`
- Variables: `active`, `terminationDetected`
- Operators: `Init`, `Next`, `Spec`, `TypeOK`, `TDCorrect`, `Quiescence`,
  `Liveness`

The supplied Apalache wrapper provides type annotations and instantiates the
same operators; it does not add a separately named observable operator.

## Deliverables

Write executable `Solution.tla` compatible with the finite wrapper.

## Source record
Grounded in the pinned [abstraction](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd840/SyncTerminationDetection.tla)
and [Apalache instance](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd840/APSyncTerminationDetection.tla).
