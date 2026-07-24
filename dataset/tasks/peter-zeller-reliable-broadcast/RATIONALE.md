# peter-zeller-reliable-broadcast

## Summary

This is an executable reliable-broadcast model built from client requests,
best-effort broadcast, explicit network bags, delivery, and rebroadcast.

## Why selected

The model combines layered communication, faulty endpoints, weak fairness,
safety, agreement, and validity. Its exact two-process, two-message model has
84,532 distinct states and completes in 12 seconds. The human-authored model
predates current coding agents. We add no protocol behavior or finite scope.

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

The package pins `https://github.com/peterzeller/TLA-broadcast-algorithms` at revision `78fc568257491910df9ad35909c989938b094f64`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned licensed repository](https://github.com/peterzeller/TLA-broadcast-algorithms/tree/78fc568257491910df9ad35909c989938b094f64)
- [Executable model](https://github.com/peterzeller/TLA-broadcast-algorithms/blob/78fc568257491910df9ad35909c989938b094f64/tla/reliable_broadcast.tla)
- [TLC configuration](https://github.com/peterzeller/TLA-broadcast-algorithms/blob/78fc568257491910df9ad35909c989938b094f64/tla/temporary.cfg)
- [Protocol notes](https://github.com/peterzeller/TLA-broadcast-algorithms/blob/78fc568257491910df9ad35909c989938b094f64/tla/readme.md)
- [Apache-2.0 license](https://github.com/peterzeller/TLA-broadcast-algorithms/blob/78fc568257491910df9ad35909c989938b094f64/LICENSE)

The source and config were committed by Peter Zeller in 2020. The pinned 2022
commit only adds the license. Imported upstream files are byte-for-byte copies.
