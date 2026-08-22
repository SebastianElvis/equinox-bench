# ArmoniK task processing level 1

## Summary

This task models the abstract task lifecycle of the ArmoniK distributed
scheduler. Tasks move through registration, staging, assignment, processing,
and finalization. The model also permits release and discard paths.

## Why selected

The task is a compact distributed-coordination anchor with both safety and
liveness checks. Its exact source configuration is finite and fast, while
the state machine still requires set-valued atomic actions, release behavior,
strong and weak fairness, and several temporal properties. It comes from the
formal model of a production distributed DAG scheduler.

No transition, property, or finite bound was added for this benchmark package.
The selected commit predates later changes that name evaluated language models
as co-authors.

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
| `task_definition` | `not_satisfied` | the current prompt-to-source audit is not_satisfied. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `not_satisfied`: the current prompt-to-source audit is not_satisfied.
<!-- tlacurator:gaps:end -->

## Source record

The package copies the root, its exact configuration, the full TLA+ dependency
closure, tool-version metadata, repository documentation, and licenses
byte-for-byte. Their hashes are recorded in `hidden-eval-data/manifest.yaml`.

**References.**

- [Pinned repository](https://github.com/aneoconsulting/ArmoniK.Spec/tree/167ed97711558100a6ba23ef94a7d213f2c2ad14)
- [Executable specification](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/TaskProcessing1.tla)
- [Exact finite configuration](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/TaskProcessing1.cfg)
- [ArmoniK project](https://github.com/aneoconsulting/ArmoniK)
- [Apache-2.0 license](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/LICENSE)
