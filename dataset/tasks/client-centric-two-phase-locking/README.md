# client-centric-two-phase-locking

## Summary

This model combines two-phase commit with strict two-phase locking. Two
transaction managers exchange votes and global decisions with two resource
managers. The resource histories are checked with a client-centric isolation
model.

## Why selected

The task covers atomic commit, lock-driven serialization, abort-on-timeout,
nondeterministic message handling, fairness, and behavior history checks. The
source config checks atomicity and serializability, not only types. It comes
from the module for a published formal-methods paper.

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

The source importer copied the complete local dependency graph, config, README, and
license byte for byte. The prompt follows the generated TLA+ behavior, not the
informal comments where their branch labels differ.

**References.**

- [Pinned repository](https://github.com/cwi-swat/tla-ci/tree/da10d932270879f5e9d21eb3ed192b2d57d99109)
- [Model-checking wrapper](https://github.com/cwi-swat/tla-ci/blob/da10d932270879f5e9d21eb3ed192b2d57d99109/ClientCentric2PL_MC.tla)
- [Protocol model](https://github.com/cwi-swat/tla-ci/blob/da10d932270879f5e9d21eb3ed192b2d57d99109/ClientCentric2PL.tla)
- [TLC configuration](https://github.com/cwi-swat/tla-ci/blob/da10d932270879f5e9d21eb3ed192b2d57d99109/ClientCentric2PL_MC.cfg)
- [ASYDE 2020 paper](https://doi.org/10.1007/978-3-030-67220-1_4)
- [BSD-2-Clause license](https://github.com/cwi-swat/tla-ci/blob/da10d932270879f5e9d21eb3ed192b2d57d99109/LICENSE)
