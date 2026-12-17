# Natural-language formalization task

## Model

Model cars circulating through ordered positions that include a one-lane
bridge. Cars in `CarsRight` move toward decreasing positions and cars in the
disjoint set `CarsLeft` move toward increasing positions. Cars may share the
bridge only when moving in the same direction, and no two cars may occupy the
same bridge position.

## State

`Positions` is a finite ordered set containing the proper bridge subset
`Bridge`, with positions before and after the bridge. The configuration
fixes the constants as follows. `CarsRight` holds the two cars `"r1"` and
`"r2"`. `CarsLeft` holds the two cars `"l1"` and `"l2"`. `Bridge` holds the
positions 4 and 5. `Positions` holds the integers 1 through 8. Each car is
identified by its string name. `V1` maps every car to a position, so its
domain is exactly `"l1"`, `"l2"`, `"r1"`, and `"r2"`. `V2` holds these car
names. `V2` is a first-in-first-out sequence of
cars queued at bridge entrances. Initially right-moving cars are at the
maximum position and left-moving cars are at the minimum position. The
initial queue is a deterministic sequence of the cars immediately before a
bridge entrance. This set contains all right-moving cars when the gap from the
end of the bridge to the maximum position is one. It contains all left-moving
cars when the gap from the minimum position to the start of the bridge is one.

## Shared-memory interaction

Four helpers select the minimum and maximum positions and the two bridge
endpoints. A right-moving position helper decreases a non-minimum position and
wraps the minimum position to the maximum position. A left-moving position
helper does the reverse. A next-location helper takes a car and chooses the
direction-specific result.

Three set helpers identify all cars, cars currently on the bridge, and cars
that are initially in the queue. A sequence helper turns a finite set into a
deterministic sequence. A direction helper takes a candidate car and requires
its direction to match every car already on the bridge.

## Transitions

A location-change action takes a car. It moves the car to its next location
and appends it to the waiting queue in two cases only: a car in `CarsRight`
reaches the position just above the bridge, or a car in `CarsLeft` reaches the
position just below the bridge. An outside-bridge move applies that change when the
destination is not on the bridge. An inside-bridge move applies it to a car
that is already on the bridge when its destination is unoccupied.

The bridge-admission action admits the queue head when the bridge is empty. It
also admits the queue head when the car is not already on the bridge, has the
same direction as all bridge traffic, and has an unoccupied destination.
Admission moves the car one position and removes the queue head. `Next`
existentially chooses a car and then an admission, outside move, or inside
move.

## Faults

There are no crashes, overtaking within the waiting queue, vehicle creation,
bridge failures, direction changes, or weak-memory effects.

## Fairness

The fairness condition requires weak fairness for each car's outside-bridge
and inside-bridge moves. It also requires weak fairness for the combined
bridge-admission action. The behavior specification permits stuttering.

## Properties

The type invariant checks locations and bounds the waiting-sequence length.
The safety invariants prohibit bridge-position collisions, respect bridge
capacity, and prevent opposite-direction cars from sharing the bridge. One
liveness property requires every car on the bridge eventually to leave it. A
second liveness property requires every car outside the bridge eventually to
enter it.

`O1`, `O2`, `O3`, and `O4` denote the configured values of `CarsRight`,
`CarsLeft`, `Bridge`, and `Positions`, respectively.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Bridge`, `CarsLeft`, `CarsRight`, `Positions`
- Variables: `V1`, `V2`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
