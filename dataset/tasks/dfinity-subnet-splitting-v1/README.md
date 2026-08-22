# Dfinity Subnet Splitting V1

## Summary

This package imports the first DFINITY subnet-splitting protocol model.

## Why selected

It is chosen because it exercises multi-phase reconfiguration and state movement.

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

The source importer copied the root, its locally resolved TLA+ dependency closure, every selected source configuration, the cited documentation, and license material byte-for-byte. The manifest pins the exact commit and SHA-256 digests.

Package status: `imported`. No `task-input/prompt.md` is included because the source documentation has not been certified as a complete operational natural-language specification.

**References.**

- [Immutable source executable root](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/subnet-splitting/Subnet_Splitting.tla)
- [Immutable source documentation](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/README.md)
- [Immutable source documentation](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/README.md)
- [Pinned source repository](https://github.com/dfinity/formal-models/tree/09151cf5ea555afe62c5055b4188cfc54c7f98bf)
