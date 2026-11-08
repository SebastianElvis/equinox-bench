# Natural-language formalization task

## Model

Specify the abstract termination-detection problem for a nonempty ring of `N`
nodes numbered 0 through `N-1`, with synchronous activation represented by
atomic state changes.

## State

`V1` maps each node to a Boolean that says whether the node is active. `V2` is
a Boolean that says whether global termination has been detected. Initially
node activity is arbitrary. Detection is initially false, except that it may
already be true when every node is inactive.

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

`O4` gives the state domains. `O3` requires detected termination to
imply that every node is inactive. `O2` requires a globally inactive
state to remain globally inactive forever. `O1` requires global
inactivity eventually to lead to detection.

## Observable Interface

Expose the following names exactly:

- Constant: `N`
- Variables: `V1`, `V2`
- Required actions: `A2(i)`, `A3(i, j)`, and the nullary
  `A1`
- Required operators: `Init`, `Next`, `Spec`, `O4`, `O3`,
  `O2`, `O1`

## Deliverables

Write an executable module named `Solution` in direct TLA+. It may
introduce helpers and auxiliary state, but the required observable state and
operators must retain the behavior above.
