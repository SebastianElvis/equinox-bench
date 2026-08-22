# mvcc-transaction-termination

## Summary

This is a multi-version concurrency-control model with snapshot visibility,
logical transaction identifiers, active and committed write conflicts,
dependency-cycle detection, and abort or commit completion.

## Why selected

The task requires an agent to combine transaction lifecycle, version choice,
conflicts, deadlock detection, and temporal fairness. The source config
checks a real termination property over three transactions. The model and its
explanatory article series are independently maintained and MIT licensed.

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

The source importer copied the root, dependencies, config, README, and license byte
for byte. The prompt preserves the exact source state, conflict rules,
fairness, and configured liveness property.

**References.**

- [Pinned repository](https://github.com/lorin/snapshot-isolation-tla/tree/5a6cd3d3b72f063784f8847731e28f291208231e)
- [MVCC model](https://github.com/lorin/snapshot-isolation-tla/blob/5a6cd3d3b72f063784f8847731e28f291208231e/MVCC.tla)
- [Model-checking wrapper](https://github.com/lorin/snapshot-isolation-tla/blob/5a6cd3d3b72f063784f8847731e28f291208231e/MCMVCC.tla)
- [TLC configuration](https://github.com/lorin/snapshot-isolation-tla/blob/5a6cd3d3b72f063784f8847731e28f291208231e/MCMVCC.cfg)
- [Design articles](https://github.com/lorin/snapshot-isolation-tla/blob/5a6cd3d3b72f063784f8847731e28f291208231e/README.md)
- [MIT license](https://github.com/lorin/snapshot-isolation-tla/blob/5a6cd3d3b72f063784f8847731e28f291208231e/LICENSE)
