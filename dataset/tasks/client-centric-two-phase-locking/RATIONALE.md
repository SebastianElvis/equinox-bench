# client-centric-two-phase-locking

## Summary

This model combines two-phase commit with strict two-phase locking. Two
transaction managers exchange votes and global decisions with two resource
managers. The resource histories are checked with a client-centric isolation
model.

## Why selected

The task covers atomic commit, lock-driven serialization, abort-on-timeout,
nondeterministic message handling, fairness, and semantic history checks. The
upstream config checks atomicity and serializability, not only types. It comes
from the artifact for a published formal-methods paper.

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

The importer copied the complete local dependency graph, config, README, and
license byte for byte. The prompt follows the generated TLA+ behavior, not the
informal comments where their branch labels differ.

**References.**

- [Pinned repository](https://github.com/cwi-swat/tla-ci/tree/da10d932270879f5e9d21eb3ed192b2d57d99109)
- [Model-checking wrapper](https://github.com/cwi-swat/tla-ci/blob/da10d932270879f5e9d21eb3ed192b2d57d99109/ClientCentric2PL_MC.tla)
- [Protocol model](https://github.com/cwi-swat/tla-ci/blob/da10d932270879f5e9d21eb3ed192b2d57d99109/ClientCentric2PL.tla)
- [TLC configuration](https://github.com/cwi-swat/tla-ci/blob/da10d932270879f5e9d21eb3ed192b2d57d99109/ClientCentric2PL_MC.cfg)
- [ASYDE 2020 paper](https://doi.org/10.1007/978-3-030-67220-1_4)
- [BSD-2-Clause license](https://github.com/cwi-swat/tla-ci/blob/da10d932270879f5e9d21eb3ed192b2d57d99109/LICENSE)
