# Natural-language formalization task

## Model

Model a token-based termination detector on a nonempty ring. Node zero starts
probes; the token moves toward lower indices; the application independently
activates/deactivates nodes.

## State

`active` is Boolean per node, `color` is white/black per node, `tpos` is token
position, and `tcolor` is token color. Initial state is any typed activity,
color, and position with a black token.

## Communication

Application sends atomically activate a target and may blacken a sender.
Token passing is atomic.

## Transitions

Node zero starts a white probe when holding the token and node/token is black.
A nonzero inactive or black-involved holder passes toward its predecessor,
combining black color and whitening itself. Active nodes send application
work or terminate.

## Faults

No faults or message loss.

## Fairness

Weak fairness applies only to token actions.

## Properties

Expose `TypeOK`, `TerminationDetection`, `Liveness`, `Inv`, and refinement
`TDSpec`.

## Observable Interface

Expose constant `N`; variables `active`, `color`, `tpos`, `tcolor`; `Init`,
`Next`, `Spec`, and every Properties operator. The wrapper must retain the
Apalache type annotations and instance relationship.

## Deliverables

Write executable `Solution.tla` accepted by the finite Apalache instance.
