# Azure Cosmos DB anomalies

## Summary

An executable Azure Cosmos DB model that encodes witness traces for behaviors
under several consistency levels.

## Why selected

It adds a real cloud-database consistency artifact with explicit read/write
histories and anomaly distinctions.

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
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `unknown` | semantic validation evidence is incomplete. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: semantic validation evidence is incomplete.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The importer copied both repositories byte-for-byte, and the primary upstream
configuration completed under the pinned TLC toolchain. The operational
reconstruction is complete, so the package is `prompt_ready`; hidden semantic
tests are not yet attached.

**References.**

- [Executable root](https://github.com/tlaplus/azure-cosmos-tla/blob/2cfd1c34cd2937f8ba2344f9285936bbb793a4a4/simple-model/AnomaliesCosmosDB.tla)
- [Protocol documentation](https://github.com/tlaplus/azure-cosmos-tla/blob/2cfd1c34cd2937f8ba2344f9285936bbb793a4a4/simple-model/README.md)
- [TLC configuration](https://github.com/tlaplus/azure-cosmos-tla/blob/2cfd1c34cd2937f8ba2344f9285936bbb793a4a4/simple-model/AnomaliesCosmosDB.cfg)
- [Pinned repository](https://github.com/tlaplus/azure-cosmos-tla/tree/2cfd1c34cd2937f8ba2344f9285936bbb793a4a4)
- [Pinned CommunityModules sources](https://github.com/tlaplus/CommunityModules/tree/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/modules)
- [Primary MIT license](https://github.com/tlaplus/azure-cosmos-tla/blob/2cfd1c34cd2937f8ba2344f9285936bbb793a4a4/LICENSE)
- [CommunityModules MIT license](https://github.com/tlaplus/CommunityModules/blob/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/LICENSE)

The external closure is exactly `FiniteSetsExt`, `Folds`, `Functions`, and
`SequencesExt`; their source paths and hashes are recorded in the manifest.
