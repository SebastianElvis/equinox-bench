# ArmoniK object processing level 2

## Summary

This task refines ArmoniK's base object lifecycle. It replaces the single
abstract finalized outcome with distinct completed and aborted outcomes, then
maps both outcomes back to the level-1 behavior.

## Why selected

This task tests whether an agent can express a behavioral refinement, not only
a standalone state machine. The exact upstream configuration checks type
safety, permanent completion or abort, and refinement of level 1. It is level
2 of the same object-processing lineage as levels 1 and 3 and is recorded as a
semantic variant rather than a distinct lineage.

No transition, property, refinement mapping, or finite bound was added for
this benchmark package. The selected commit predates later model-co-authored
changes.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `task.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine evidence alone does not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic evidence only. It does not define the protocol.

## Evidence

<!-- tlacurator:evidence:start -->
| Property | State | Explanation |
|---|---|---|
| `source_provenance` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `not_satisfied` | the recorded bounded execution did not pass. |
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `unknown` | semantic validation evidence is not present. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the recorded bounded execution did not pass.
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: semantic validation evidence is not present.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The package contains the byte-exact root, configuration, refinement
dependencies, external library dependencies, metadata, and licenses. All
hashes are recorded in `task.yaml`.

**References.**

- [Pinned repository](https://github.com/aneoconsulting/ArmoniK.Spec/tree/167ed97711558100a6ba23ef94a7d213f2c2ad14)
- [Executable specification](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/ObjectProcessing2.tla)
- [Exact finite configuration](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/ObjectProcessing2.cfg)
- [Level-1 theorem interface used by the refinement](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/ObjectProcessing1Theorems.tla)
- [Apache-2.0 license](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/LICENSE)
