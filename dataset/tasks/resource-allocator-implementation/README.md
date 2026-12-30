# resource-allocator-implementation

**Default score plan.**

This package shares its source revision, root module, and configurations
with `priority-message-resource-pool`. Both describe the same transition system.
The manifest records `duplicate_lineage` so the default plan counts this
algorithm once. An explicit task list can still select this package.

## Summary

The implementation-level transition system in the source resource-allocator refinement chain.

## Why selected

It tests whether an agent can formalize a lower-level scheduling implementation whose refinement to the abstract allocator is checked source.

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
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
<!-- tlacurator:gaps:end -->

## Source record

The source importer copied the executable root, its complete locally resolved TLA+
dependency closure, every declared checker configuration and document, and the
source license byte-for-byte. `hidden-eval-data/manifest.yaml` records a SHA-256 digest
for every copied file.

Package status: `imported`: the source module is preserved and validated, but the declared prose does not yet provide a sufficiently complete operational description for an NL-to-TLA+ prompt.

**References.**

- [source executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/AllocatorImplementation.tla)
- [source documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/README)
- [source documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/allocator.pdf)
- [source documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/manifest.json)
- [Pinned source repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
