# mvcc-transaction-termination

## Summary

This is a multi-version concurrency-control model with snapshot visibility,
logical transaction identifiers, active and committed write conflicts,
dependency-cycle detection, and abort or commit completion.

## Why selected

The task requires an agent to combine transaction lifecycle, version choice,
conflicts, deadlock detection, and temporal fairness. The upstream config
checks a real termination property over three transactions. The model and its
explanatory article series are independently maintained and MIT licensed.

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

The importer copied the root, dependencies, config, README, and license byte
for byte. The prompt preserves the exact source state, conflict rules,
fairness, and configured liveness property.

**References.**

- [Pinned repository](https://github.com/lorin/snapshot-isolation-tla/tree/5a6cd3d3b72f063784f8847731e28f291208231e)
- [MVCC model](https://github.com/lorin/snapshot-isolation-tla/blob/5a6cd3d3b72f063784f8847731e28f291208231e/MVCC.tla)
- [Model-checking wrapper](https://github.com/lorin/snapshot-isolation-tla/blob/5a6cd3d3b72f063784f8847731e28f291208231e/MCMVCC.tla)
- [TLC configuration](https://github.com/lorin/snapshot-isolation-tla/blob/5a6cd3d3b72f063784f8847731e28f291208231e/MCMVCC.cfg)
- [Design articles](https://github.com/lorin/snapshot-isolation-tla/blob/5a6cd3d3b72f063784f8847731e28f291208231e/README.md)
- [MIT license](https://github.com/lorin/snapshot-isolation-tla/blob/5a6cd3d3b72f063784f8847731e28f291208231e/LICENSE)
