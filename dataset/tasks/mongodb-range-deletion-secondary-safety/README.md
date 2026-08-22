# Mongodb Range Deletion Secondary Safety

## Summary

This rationale describes the `mongodb-range-deletion-secondary-safety` task package. The scored prompt defines the reconstruction task when the task definition is ready.

## Why selected

The curator has not recorded a task-specific selection reason. Treat this omission as a curation gap. Do not infer dataset value from the curator status or from a bounded execution result.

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

The package pins `https://github.com/mongodb/mongo` at revision `ddcda7a3b670c3d3b7cbc08f912723fa3d2ba7af`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned source repository](https://github.com/mongodb/mongo/tree/ddcda7a3b670c3d3b7cbc08f912723fa3d2ba7af)
- [Source license](https://github.com/mongodb/mongo/blob/ddcda7a3b670c3d3b7cbc08f912723fa3d2ba7af/src/mongo/tla_plus/Sharding/TxnsCollectionIncarnation/TxnsCollectionIncarnation.tla)
