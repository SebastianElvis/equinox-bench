# UNOdb optimistic-lock-coupling upsert and erase

## Summary

This task models the compare-and-set safety step of an upsert that decides to
erase a value in an optimistic-lock-coupled adaptive radix tree. It includes a
concurrent writer that can update, remove, or reinsert the same key.

## Why selected

This is a production concurrent-data-structure protocol with a clear stale
observation hazard. It tests whether an agent preserves the release,
retraversal, version validation, retry, write-lock, erase, and absent-key
insert paths. The exact source config checks five meaningful invariants over
3,592 distinct states.

Only this stage is selected from the twelve related UNOdb OLC stages, so the
benchmark does not count small variations of one lineage as separate tasks.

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
| `semantic_validation` | `unknown` | semantic validation evidence is not present. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `semantic_validation` is `unknown`: semantic validation evidence is not present.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The root, config, README, and license are copied byte-for-byte from commit
`7f2e05b3a1d14b9fd2742a92b86778c1a5bf04f8`. No transition, invariant,
constant, scope, constraint, or checker option is changed. The configured
liveness result remains diagnostic because the exact config uses a state
constraint. The `semantic_validation` property remains `unknown`.

**References.**

- [Pinned repository](https://github.com/unodb-dev/unodb/tree/7f2e05b3a1d14b9fd2742a92b86778c1a5bf04f8)
- [Pinned TLA+ root](https://github.com/unodb-dev/unodb/blob/7f2e05b3a1d14b9fd2742a92b86778c1a5bf04f8/spec/tla/OLCUpsertErase.tla)
- [Pinned TLC config](https://github.com/unodb-dev/unodb/blob/7f2e05b3a1d14b9fd2742a92b86778c1a5bf04f8/spec/tla/OLCUpsertErase.cfg)
- [Upstream verification README](https://github.com/unodb-dev/unodb/blob/7f2e05b3a1d14b9fd2742a92b86778c1a5bf04f8/spec/tla/README.md)
- [Apache-2.0 license](https://github.com/unodb-dev/unodb/blob/7f2e05b3a1d14b9fd2742a92b86778c1a5bf04f8/LICENSE)
