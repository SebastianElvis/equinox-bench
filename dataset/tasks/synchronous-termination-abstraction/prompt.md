# Natural-language formalization task

## Model

Specify the abstract termination-detection problem for a nonempty ring of `N`
nodes numbered 0 through `N-1`, with synchronous activation represented by
atomic state changes.

## State

Record whether each node is active and a Boolean saying whether global
termination has been detected. Initially node activity is arbitrary. Detection
is initially false, except that it may already be true when every node is
inactive.

## Communication

Communication is abstracted into an atomic wakeup: an active node can make any
node active. There are no explicit messages or channels.

## Transitions

- An active node may terminate and become inactive. In that same step,
  detection may either keep its old value or become the new global
  termination predicate.
- An active node may wake any node, making the target active while preserving
  the detection flag.
- When every node is inactive, the detector may set the detection flag true.

`Next` is the disjunction of these actions and the behavior permits
stuttering.

## Faults

No faults are represented.

## Fairness

Require weak fairness of the explicit detection action only. Termination and
wakeup actions are controlled by the environment and are not fair.

## Properties

`TypeOK` gives the state domains. `TDCorrect` requires detected termination to
imply that every node is inactive. `Quiescence` requires a globally inactive
state to remain globally inactive forever. `Liveness` requires global
inactivity eventually to lead to detection.

## Observable Interface

Expose the following names exactly:

- Constant: `N`
- Variables: `active`, `terminationDetected`
- Required actions: `Terminate(i)`, `Wakeup(i, j)`, and the nullary
  `DetectTermination`
- Required operators: `Init`, `Next`, `Spec`, `TypeOK`, `TDCorrect`,
  `Quiescence`, `Liveness`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. It may
introduce helpers and auxiliary state, but the required observable state and
operators must retain the behavior above.

## Source record
This prompt paraphrases every initialization, transition, fairness, and
property comment in the pinned
[synchronous termination abstraction](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd840/SyncTerminationDetection.tla)
and its
[EWD 840 README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd840/README.md).
