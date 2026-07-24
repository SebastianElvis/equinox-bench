# Natural-language formalization task

## Model

Model a CPU-sampling signal handler that can insert new stack keys into a
shared dictionary while the main output thread iterates the dictionary. Keys
come from a finite set `Keys`. The Boolean constant `UseSnapshot` selects the
fixed snapshot algorithm when true and the buggy live-view algorithm when
false.

Each handler insertion, output-loop start, and iteration step is atomic. A
handler may run between any two output steps, but not inside one dictionary
mutation. A live dictionary iterator faults if the dictionary key set changes
after iteration starts. A snapshot iterator is decoupled from later inserts.

## State

`live` is the current set of shared dictionary keys. `outPC` is `idle`,
`iterating`, `done`, or `fault`. `snap` records the keys present when the output
loop starts. In live-view mode it serves as the expected entry-time key set.
`visited` records the keys already emitted by the output loop.

Initially all three key sets are empty and the output thread is idle.

## Shared-memory interaction

`HandlerFire(k)` may add a key from `Keys` that is not already in `live`. It
does not change output control or iterator state.

`OutputStart` moves an idle output thread to iteration, copies the current
`live` key set into `snap`, and clears `visited`.

In snapshot mode, an iteration step visits one unvisited snapshot key, or
finishes when all snapshot keys have been visited. Later handler inserts do not
change this iteration. In live-view mode, an iteration step faults when `live`
differs from its entry-time key set. Otherwise it visits one live key, or
finishes after all live keys have been visited. Completed and faulted output
states may stutter.

## Transitions

Expose `HandlerFire(k)`, `OutputStart`, `IterStepSnapshot`, and `IterStepLive`
as separate actions. `Next` chooses one enabled action, including terminal
stuttering after completion or fault.

## Faults

The only modeled fault is a dictionary-size change detected by live iteration.
There are no crashes, key removals, overwrites, handler failures, weak-memory
effects, or non-atomic dictionary mutations.

## Fairness

`Spec` has no fairness assumption. Scheduling is fully nondeterministic.

## Properties

`TypeOK` constrains the three sets to `Keys` and the output state to its four
control values. `NoIterationFault` requires the output state never to be
`fault`. `SnapshotSound` requires every visited key to belong to the captured
snapshot in snapshot mode. `SnapshotComplete` requires a completed snapshot
iteration to have visited exactly the captured keys.

The supplied fixed configuration sets `UseSnapshot` to true and requires all
four invariants to hold over three keys. The paired upstream bug configuration
sets `UseSnapshot` to false. It is intentionally expected to violate
`NoIterationFault` after a handler adds a key during live iteration.

## Observable Interface

Expose exactly these source names and arities:

- Constants: `Keys`, `UseSnapshot`
- Variables: `live`, `outPC`, `snap`, `visited`
- Actions: `HandlerFire(k)`, `OutputStart`, `IterStepSnapshot`, `IterStepLive`
- Operators: `vars`, `Init`, `Next`, `Spec`, `NoIterationFault`,
  `SnapshotComplete`, `SnapshotSound`, `TypeOK`

Auxiliary state and helper operators are allowed, but they must not change the
projected behavior of the required state and actions.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. Keep the
required observable names and action parameters. The module must support both
the fixed and bug constant assignments without changing its transitions.

## Source record
This description is derived from the pinned Scalene
[TLA+ model](https://github.com/plasma-umass/scalene/blob/c2e9e17b2ae499cdcdf549a0f12862d8307634f5/formal/tla/SignalSafety.tla),
[fixed configuration](https://github.com/plasma-umass/scalene/blob/c2e9e17b2ae499cdcdf549a0f12862d8307634f5/formal/tla/SignalSafety_Fix.cfg),
[bug configuration](https://github.com/plasma-umass/scalene/blob/c2e9e17b2ae499cdcdf549a0f12862d8307634f5/formal/tla/SignalSafety_Bug.cfg),
and [formal README](https://github.com/plasma-umass/scalene/blob/c2e9e17b2ae499cdcdf549a0f12862d8307634f5/formal/README.md#1-signal--iteration-safety--tlasignalsafetytla).
