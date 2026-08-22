# one-shot-primary-backup-replication

## Summary

This is an executable model of one client writing one value through a
crash-stop primary to backup replicas. It models FIFO messages, asynchronous
failure notification, changing membership views, retry through a new primary,
and response collection before completion.

## Why selected

The task is small enough for fast exhaustive checking but still combines
replication, crashes, messages, membership views, and client retry. Its
agreement property checks the important result after client success. The
source project supplies the complete model, finite config, property, prose,
and license. We add no protocol behavior, bounds, or invariants.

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

The source importer copied the root, config, README, and license byte-for-byte. The
manifest records every source path and SHA-256 digest. The prompt paraphrases
only the pinned source and keeps its exact public names.

**References.**

- [Pinned repository](https://github.com/danwt/demo-primary-backup-replication/tree/6859293ce7c1fcd2df0960323ac0cf3a86f96e1c)
- [Executable model](https://github.com/danwt/demo-primary-backup-replication/blob/6859293ce7c1fcd2df0960323ac0cf3a86f96e1c/spec.tla)
- [TLC configuration](https://github.com/danwt/demo-primary-backup-replication/blob/6859293ce7c1fcd2df0960323ac0cf3a86f96e1c/spec.cfg)
- [Protocol documentation](https://github.com/danwt/demo-primary-backup-replication/blob/6859293ce7c1fcd2df0960323ac0cf3a86f96e1c/README.md)
- [GPL-3.0 license](https://github.com/danwt/demo-primary-backup-replication/blob/6859293ce7c1fcd2df0960323ac0cf3a86f96e1c/LICENSE)
