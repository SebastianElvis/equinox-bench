# fortress-rollback-input-queue

## Summary

This is the executable model of Fortress Rollback's circular input queue. It
covers insertion, predictions, rollback tracking, requested-frame protection,
discard, runtime delay, wraparound, and deterministic freezing after peer
removal.

## Why selected

The task comes from a production concurrency project and maps to its Rust
implementation. Its freeze behavior is more complex than a normal bounded
queue: peer-removal paths must converge on an agreed input, while missing
frames fail safely. Upstream provides the config, behavioral safety invariant,
detailed docs, and license. We add no behavior, bounds, or invariants.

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

The importer copied the root, config, three documents, and license
byte-for-byte. The manifest records every path and SHA-256 digest. The prompt
paraphrases only pinned materials and keeps exact public names.

**References.**

- [Pinned repository](https://github.com/wallstop/fortress-rollback/tree/224f325bb22405c59c4826d1fb276d77b39d5429)
- [Executable model](https://github.com/wallstop/fortress-rollback/blob/224f325bb22405c59c4826d1fb276d77b39d5429/specs/tla/InputQueue.tla)
- [TLC configuration](https://github.com/wallstop/fortress-rollback/blob/224f325bb22405c59c4826d1fb276d77b39d5429/specs/tla/InputQueue.cfg)
- [Model documentation](https://github.com/wallstop/fortress-rollback/blob/224f325bb22405c59c4826d1fb276d77b39d5429/specs/tla/README.md)
- [Production architecture](https://github.com/wallstop/fortress-rollback/blob/224f325bb22405c59c4826d1fb276d77b39d5429/docs/architecture.md)
- [Specification mapping](https://github.com/wallstop/fortress-rollback/blob/224f325bb22405c59c4826d1fb276d77b39d5429/docs/specs/spec-divergences.md)
- [MIT license](https://github.com/wallstop/fortress-rollback/blob/224f325bb22405c59c4826d1fb276d77b39d5429/LICENSE-MIT)
