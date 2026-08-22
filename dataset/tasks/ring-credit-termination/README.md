# Ring credit termination detection

## Summary

Workers exchange application messages while a colored control token circulates
around a logical ring, accumulating sent-minus-received credit and detecting
global termination only after a clean passive round.

## Why selected

Termination detection combines local activity, messages in flight, conserved
credit, token epochs, and a global liveness conclusion. It is an expert
distributed-systems task whose subtlety comes from the relationship among
subprotocols rather than from a large state schema alone.

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `hidden-eval-data/manifest.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

Sends and receives update opposite sides of credit; backward activity colors
the relevant worker; passive workers contribute state exactly once per token
visit; an inconclusive round resets correctly; and detection requires zero
aggregate credit, a white token, and global passivity. Simplified empty-channel
or all-passive tests are unsound.

**Scope and assumptions.**

These configurations define machine-checking scopes. They do not change the protocol behavior.

- `small`: `task-input/configurations/small.cfg` with a 120-second timeout and a 200000-state limit.
- `medium`: `task-input/configurations/medium.cfg` with a 600-second timeout and a 1500000-state limit.
- `edge`: `task-input/configurations/edge.cfg` with a 120-second timeout and a 20000-state limit.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `unknown` | the bounded execution record does not match the current package records. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
<!-- tlacurator:gaps:end -->

## Source record

The task is adapted from the MIT-licensed official TLA+ EWD998/Safra example.
Its structured prose, anonymized observable API, finite configurations, hidden
traces, fairness cases, and retained mutants are benchmark-specific curation.

**References.**

- [Official TLA+ EWD998 module](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd998)
