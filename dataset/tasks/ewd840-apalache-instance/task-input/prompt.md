# Natural-language formalization task

## Model

Model a token-based termination detector on a nonempty ring. Node zero starts
probes; the token moves toward lower indices; the application independently
activates/deactivates nodes.

## State

`V1` maps each node to its activity Boolean. `V2` maps each node to
`"white"` or `"black"`. `V4` is the token position, and `V3` is the token
color. Initially, activity, node colors, and token position are arbitrary in
their domains, and the token is black.

## Communication

Application sends atomically activate a target and may blacken a sender.
Token passing is atomic.

## Transitions

`A3` lets node zero start a white probe when it holds the token and either
the node or token is black. `A4(i)` lets a nonzero inactive or black-involved
holder pass the token to its predecessor. A black holder stains the token,
and the holder becomes white. `A6` combines `A3` and `A4`.

`A5(i)` lets active node `i` activate another node. It paints `i` black when
the receiver has a larger index. `A1(i)` makes active node `i` inactive.
`A2` combines `A5` and `A1`. `Next` combines `A6` and `A2`.

## Faults

No faults or message loss.

## Fairness

Weak fairness applies only to token actions.

## Properties

`O3` is `{ "white", "black" }`, and `O8` is `0..N-1`. `O13` checks all
state types. `O14` says all nodes are inactive. `O15` says inactive white
node zero holds a white token. `O11` says `O15` implies `O14`, and `O6`
says `O14` leads to `O15`.

`O5` is true when nodes above the token are inactive, a node at or below the
token is black, or the token is black. `O2` starts from `O13 /\ O5` and then
permits `Next` and stuttering. `O10` is the synchronous termination behavior.
It uses `V1` as abstract activity and `O15` as abstract detection. It permits
abstract termination, wakeup, detection, and stuttering, with weak fairness
of detection.

`O12` says the token is black. `O7` says node colors never change. `O4` says
repeated inactivity of every node leads to detection. `O9` replaces token
fairness with weak fairness of all `Next`. `O1` says that eventual permanent
absence of sends leads to all nodes becoming inactive.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `N`
- Variables: `V1`, `V2`, `V3`, `V4`
- Actions: `A1(i)`, `A2`, `A3`, `A4(i)`, `A5(i)`, `A6`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14`, `O15`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
