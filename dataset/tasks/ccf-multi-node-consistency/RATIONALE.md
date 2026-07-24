# CCF multi-node consistency

## Summary

CCF's bounded multi-node consistency model, extending its single-node history
with view changes, rollback, and ledger truncation.

## Why selected

It adds a difficult interaction among transaction visibility, invalidation,
rollback, and leader/view evolution from an industrial artifact.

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
| `semantic_validation` | `satisfied` | the semantic contract passed exact bidirectional source identity. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `task_definition` is `unknown`: the observable interface is missing.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The importer copied both repositories byte-for-byte, and the primary upstream
configuration completed under the pinned TLC toolchain. The operational
reconstruction is complete, so the package is `prompt_ready`; hidden semantic
tests are not yet attached.

**References.**

- [Executable root](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MCMultiNode.tla)
- [Protocol module](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MultiNode.tla)
- [TLC configuration](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MCMultiNode.cfg)
- [Pinned CCF repository](https://github.com/microsoft/CCF/tree/ded6766afb0dbe0604f70a1e67c5ac29a158a162)
- [Pinned CommunityModules sources](https://github.com/tlaplus/CommunityModules/tree/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/modules)
- [CCF Apache-2.0 license](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/LICENSE)
- [CommunityModules MIT license](https://github.com/tlaplus/CommunityModules/blob/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/LICENSE)

The external closure is exactly `FiniteSetsExt`, `Folds`, `Functions`, and
`SequencesExt`; their source paths and hashes are recorded in the manifest.
