# Natural-language formalization task

## Model

Model cars circulating through ordered positions that include a single-lane
bridge. Cars in `CarsRight` move toward decreasing positions and cars in the
disjoint set `CarsLeft` move toward increasing positions. Cars may share the
bridge only when moving in the same direction, and no two cars may occupy the
same bridge position.

## State

`Positions` is a finite ordered set containing the proper bridge subset
`Bridge`, with positions before and after the bridge. `Location` maps every
car to a position. `WaitingBeforeBridge` is a first-in-first-out sequence of
cars queued at bridge entrances. Initially right-moving cars are at the
maximum position and left-moving cars are at the minimum position. The
initial queue is a deterministic sequence of `CarsBeforeBridge`: all
right-moving cars are in that set when the gap from `EndBridge` to `EndPos`
is one, and all left-moving cars are in it when the gap from `StartPos` to
`StartBridge` is one.

## Shared-memory interaction

`StartPos`, `EndPos`, `StartBridge`, and `EndBridge` select the extrema of the
position and bridge sets. `RMove(pos)` decreases a non-minimum position and
wraps the minimum to the maximum; `LMove(pos)` does the reverse.
`NextLocation(car)` chooses the direction-specific result.

`Cars`, `CarsInBridge`, and `CarsBeforeBridge` identify all cars, cars
currently on the bridge, and initially queued cars. `SeqFromSet(S)` turns a
finite set into a deterministic sequence. `HaveSameDirection(car)` requires
the candidate's direction to match every car already on the bridge.

## Transitions

`ChangeLocation(car)` moves one car to `NextLocation(car)` and appends it to
the waiting queue when it reaches an entrance immediately outside the bridge.
`MoveOutsideBridge(car)` applies that move when the destination is not on the
bridge. `MoveInsideBridge(car)` moves a car already on the bridge when its
destination is unoccupied.

`EnterBridge` admits the queue head when the bridge is empty, or when it is
not already on the bridge, has the same direction as all bridge traffic, and
its destination is unoccupied. Admission moves the car one position and
removes the queue head. `Next` existentially chooses a car and then an
admission, outside move, or inside move.

## Faults

There are no crashes, overtaking within the waiting queue, vehicle creation,
bridge failures, direction changes, or weak-memory effects.

## Fairness

`Fairness` requires weak fairness, for every car, of `MoveOutsideBridge(car)`,
`MoveInsideBridge(car)`, and `EnterBridge`. `Spec` includes these assumptions
and permits stuttering.

## Properties

`TypeOK` checks locations and bounds the waiting-sequence length.
`Invariants` prohibits bridge-position collisions, respects bridge capacity,
and prevents opposite-direction cars from sharing the bridge.
`CarsInBridgeExitBridge` requires every car on the bridge eventually to leave
it. `CarsEnterBridge` requires every car outside the bridge eventually to
enter it.

## Observable Interface

Expose exactly:

- Constants: `CarsRight`, `CarsLeft`, `Bridge`, `Positions`
- Variables: `Location`, `WaitingBeforeBridge`
- Actions: `ChangeLocation(car)`, `MoveOutsideBridge(car)`,
  `MoveInsideBridge(car)`, `EnterBridge`
- Operators: `StartPos`, `EndPos`, `StartBridge`, `EndBridge`,
  `SeqFromSet(S)`, `Cars`, `CarsInBridge`, `CarsBeforeBridge`, `RMove(pos)`,
  `LMove(pos)`, `NextLocation(car)`, `HaveSameDirection(car)`, `Init`, `Next`,
  `Fairness`, `Spec`, `Invariants`, `TypeOK`, `CarsInBridgeExitBridge`,
  `CarsEnterBridge`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[single-lane bridge protocol](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SingleLaneBridge/SingleLaneBridge.tla),
[checker module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SingleLaneBridge/MC.tla),
and [artifact manifest](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SingleLaneBridge/manifest.json).
