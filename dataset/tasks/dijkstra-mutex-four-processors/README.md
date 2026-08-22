# Dijkstra Mutex Four Processors

## Summary

The source four-processor safety checker for Dijkstra's mutual-exclusion algorithm.

## Why selected

It is a classic shared-memory concurrency anchor with asymmetric process roles and a bounded configuration maintained by the source module.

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

The repository's existing breadth importer copied the executable root, its
locally resolved TLA+ dependency closure, all selected source TLC
configurations, the cited source documentation, and the MIT license
byte-for-byte. `hidden-eval-data/manifest.yaml` records the immutable commit and SHA-256
digest of every copied file.

Package status: `prompt_ready`. `task-input/prompt.md` states the shared flags, favored
process, decomposed contention and scan steps, per-process fairness, and
mutual-exclusion obligation from the pinned module.

**References.**

- [Immutable source executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/dijkstra-mutex/DijkstraMutex.toolbox/Safety-4-processors/MC.tla)
- [Immutable source documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/dijkstra-mutex/manifest.json)
- [Pinned source repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
