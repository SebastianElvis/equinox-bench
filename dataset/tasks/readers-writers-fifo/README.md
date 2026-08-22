# FIFO readers-writers admission

## Summary

Actors enqueue read or write requests in a single FIFO queue. Compatible
readers may be admitted while writers require exclusive access, and active
actors later finish.

## Why selected

This task is an accessible shared-memory anchor that still requires queue
ordering, compatibility, and nontrivial action guards. It provides a bridge
between simple phase machines and harder lock or concurrent-data-structure
tasks.

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `hidden-eval-data/manifest.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

The head request controls admission; writers exclude all other active users;
readers cannot bypass an earlier writer; duplicate requests are constrained;
and finishing changes only the relevant active set. Accepting arbitrary
compatible requests would preserve mutual exclusion but violate FIFO behavior.

**Scope and assumptions.**

The small configuration is the source configuration with three actors.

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

The task uses the MIT-licensed official TLA+ Examples FIFO readers-writers
module. It keeps the source API and finite configuration.

**References.**

- [Official TLA+ ReadersWriters modules](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ReadersWriters)
