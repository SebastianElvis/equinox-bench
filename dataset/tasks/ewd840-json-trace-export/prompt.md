# Natural-language formalization task

## Model

Use the same nonempty-ring token termination detector as the source model,
including arbitrary typed initial node states and application activity.

## State

Expose `active`, node `color`, token position `tpos`, and token color
`tcolor`; the exporter introduces no protocol state.

## Communication

Application sends activate targets; the detector token moves atomically to
predecessors.

## Transitions

Retain all source initiation, pass, application-send, and terminate actions
unchanged.

## Faults

No faults.

## Fairness

Weak fairness applies to detector-controlled token steps only.

## Properties

Retain `Inv` and define `JsonInv` as: either the real invariant holds, or the
complete TLC `Trace` is serialized to `trace.json` and the checker exit flag
is set. This instrumentation must not weaken protocol behavior.

## Observable Interface

Expose source constant `N`, variables `active`, `color`, `tpos`, `tcolor`,
all EWD840 operators, and exporter operator `JsonInv`.

## Deliverables

Write executable `Solution.tla` with equivalent JSON counterexample export.

## Source record
Grounded in the pinned [detector](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd840/EWD840.tla)
and [JSON trace wrapper](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd840/EWD840_json.tla).
