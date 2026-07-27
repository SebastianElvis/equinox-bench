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

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `task.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

Sends and receives update opposite sides of credit; backward activity colors
the relevant worker; passive workers contribute state exactly once per token
visit; an inconclusive round resets correctly; and detection requires zero
aggregate credit, a white token, and global passivity. Simplified empty-channel
or all-passive tests are unsound.

**Scope and assumptions.**

These configurations define machine-checking scopes. They do not change the protocol semantics.

- `small`: `public/small.cfg` with a 120-second timeout and a 200000-state limit.
- `medium`: `public/medium.cfg` with a 600-second timeout and a 1500000-state limit.
- `edge`: `public/edge.cfg` with a 120-second timeout and a 20000-state limit.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `not_satisfied` | the recorded bounded execution did not pass. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
| `semantic_validation` | `unknown` | a semantic validation record is not present. |
| `evaluator_validation` | `satisfied` | the evaluator and its machine audit records are complete. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the recorded bounded execution did not pass.
- `semantic_validation` is `unknown`: a semantic validation record is not present.
<!-- tlacurator:gaps:end -->

## Source record

The task is adapted from the MIT-licensed official TLA+ EWD998/Safra example.
Its structured prose, anonymized observable API, finite configurations, hidden
traces, fairness cases, and retained mutants are benchmark-specific curation.

**References.**

- [Official TLA+ EWD998 artifact](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd998)
