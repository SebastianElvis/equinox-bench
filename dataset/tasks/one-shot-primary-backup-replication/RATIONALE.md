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
upstream project supplies the complete model, finite config, property, prose,
and license. We add no protocol behavior, bounds, or invariants.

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

The importer copied the root, config, README, and license byte-for-byte. The
manifest records every upstream path and SHA-256 digest. The prompt paraphrases
only the pinned source and keeps its exact public names.

**References.**

- [Pinned repository](https://github.com/danwt/demo-primary-backup-replication/tree/6859293ce7c1fcd2df0960323ac0cf3a86f96e1c)
- [Executable model](https://github.com/danwt/demo-primary-backup-replication/blob/6859293ce7c1fcd2df0960323ac0cf3a86f96e1c/spec.tla)
- [TLC configuration](https://github.com/danwt/demo-primary-backup-replication/blob/6859293ce7c1fcd2df0960323ac0cf3a86f96e1c/spec.cfg)
- [Protocol documentation](https://github.com/danwt/demo-primary-backup-replication/blob/6859293ce7c1fcd2df0960323ac0cf3a86f96e1c/README.md)
- [GPL-3.0 license](https://github.com/danwt/demo-primary-backup-replication/blob/6859293ce7c1fcd2df0960323ac0cf3a86f96e1c/LICENSE)
