# Chang Roberts Ring Election Checker

**Default score plan.**

This package shares its source revision, root module, and configurations
with `chang-roberts-election`. Both describe the same transition system.
The manifest records `duplicate_lineage` so the default plan counts this
algorithm once. An explicit task list can still select this package.

## Summary

A finite TLC checker for the Chang-Roberts leader-election algorithm on a unidirectional ring with unique process identifiers.

## Why selected

It is a classic distributed-election anchor with explicit correctness and liveness obligations and a compact but nontrivial message-passing state space.

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement `task-input/interface.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

The curator has not recorded task-specific near-miss behavior. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
<!-- tlacurator:gaps:end -->

## Source record

The repository's existing breadth importer copied the executable root, its
locally resolved TLA+ dependency closure, all selected source TLC
configurations, the cited source documentation, and the MIT license
byte-for-byte. `hidden-eval-data/manifest.yaml` records the immutable commit and SHA-256
digest of every copied file.

The structured prompt is a faithful prose paraphrase of the algorithm,
transition, fairness, and property comments in the immutable source
`ChangRoberts.tla` dependency and the linked README. It contains no copied
TLA+ expressions; only the separately declared observable API preserves exact
names.

Package status: `prompt_ready`. The source comments describe initialization,
every message-handling branch, weak fairness, correctness, and liveness
completely enough for independent reconstruction.

**References.**

- [Immutable source executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/chang_roberts/MCChangRoberts.tla)
- [Immutable source documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/chang_roberts/README.md)
- [Pinned source repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
