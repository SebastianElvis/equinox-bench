# unreliable-failure-detector

## Summary

Specify an unreliable failure detector in a clean-crash computation model following the Chandra-Toueg lineage. Preserve strong completeness and eventual strong accuracy.

## Why selected

It directly exercises crash detection and eventual timing-sensitive accuracy, adding liveness-flavored assumptions that differ from agreement and broadcast.

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `hidden-eval-data/manifest.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

The curator has not recorded task-specific near-miss behavior. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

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

The source importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `hidden-eval-data/manifest.yaml` records a SHA-256 digest for
every copied file.

The operational prompt is grounded in the linked source modules and
documentation. The Observable Interface was mechanically extracted after
import:

- constants: `Messages, Boxes, Proc, d0, SendPoint, PredictPoint, N, T, DELTA, PHI`
- variables: `inTransit, inDelivery, suspected, delta, fromLastHeard, localClock, outgoingMessages, procPause, moved, failed, F`
- detected Init/Next/Spec-family definitions: `Init, Next, Spec`
- checker entry points: `SPECIFICATION Spec`

Package status: `prompt_ready`: the imported source module is validated and
the prompt now states the timing model, process schedule, heartbeat behavior,
adaptive suspicion rule, and required temporal properties.

**References.**

- [source protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/detector_chan96/EnvironmentController.tla)
- [source prose used for the behavior prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/detector_chan96/README.md)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
