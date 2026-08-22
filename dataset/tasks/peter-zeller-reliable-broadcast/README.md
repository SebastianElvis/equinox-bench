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
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
<!-- tlacurator:gaps:end -->

## Source record

The package pins `https://github.com/peterzeller/TLA-broadcast-algorithms` at revision `78fc568257491910df9ad35909c989938b094f64`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned licensed repository](https://github.com/peterzeller/TLA-broadcast-algorithms/tree/78fc568257491910df9ad35909c989938b094f64)
- [Executable model](https://github.com/peterzeller/TLA-broadcast-algorithms/blob/78fc568257491910df9ad35909c989938b094f64/tla/reliable_broadcast.tla)
- [TLC configuration](https://github.com/peterzeller/TLA-broadcast-algorithms/blob/78fc568257491910df9ad35909c989938b094f64/tla/temporary.cfg)
- [Protocol notes](https://github.com/peterzeller/TLA-broadcast-algorithms/blob/78fc568257491910df9ad35909c989938b094f64/tla/readme.md)
- [Apache-2.0 license](https://github.com/peterzeller/TLA-broadcast-algorithms/blob/78fc568257491910df9ad35909c989938b094f64/LICENSE)

The source and config were committed by Peter Zeller in 2020. The pinned 2022
commit only adds the license. Imported source files are byte-for-byte copies.
