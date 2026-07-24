# Mongodb Range Deletion Secondary Safety

## Summary

This dossier records the `mongodb-range-deletion-secondary-safety` task package. The scored prompt defines the reconstruction task when the task definition is ready.

## Why selected

The curator has not recorded a task-specific selection reason. Treat this omission as a curation gap. Do not infer dataset value from the curator status or from a bounded execution result.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement `interface.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine evidence alone does not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic evidence only. It does not define the protocol.

## Evidence

<!-- tlacurator:evidence:start -->
| Property | State | Explanation |
|---|---|---|
| `source_provenance` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
| `semantic_validation` | `unknown` | semantic validation evidence is incomplete. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `semantic_validation` is `unknown`: semantic validation evidence is incomplete.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The package pins `https://github.com/mongodb/mongo` at revision `ddcda7a3b670c3d3b7cbc08f912723fa3d2ba7af`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned upstream repository](https://github.com/mongodb/mongo/tree/ddcda7a3b670c3d3b7cbc08f912723fa3d2ba7af)
- [Source license](https://github.com/mongodb/mongo/blob/ddcda7a3b670c3d3b7cbc08f912723fa3d2ba7af/src/mongo/tla_plus/Sharding/TxnsCollectionIncarnation/TxnsCollectionIncarnation.tla)
