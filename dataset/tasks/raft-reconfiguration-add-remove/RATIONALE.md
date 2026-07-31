# Raft Reconfiguration Add Remove

## Summary

This package imports a Raft add/remove reconfiguration model.

## Why selected

It is chosen because it tests dynamic membership with a source-authored executable variant.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `task.yaml`. The machine-readable behavior contract and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

The curator has not recorded task-specific near-miss behavior. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `unknown` | the observable interface is missing, so the bounded execution reached no declared action. |
| `task_definition` | `unknown` | the observable interface is missing. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the observable interface is missing, so the bounded execution reached no declared action.
- `task_definition` is `unknown`: the observable interface is missing.
<!-- tlacurator:gaps:end -->

## Source record

The source importer copied the root, its locally resolved TLA+ dependency closure, every selected source configuration, the cited documentation, and license material byte-for-byte. The manifest pins the exact commit and SHA-256 digests.

Package status: `imported`. No `PROMPT.md` is included because the source documentation has not been certified as a complete operational natural-language specification.

**References.**

- [Immutable source executable root](https://github.com/Vanlightly/raft-tlaplus/blob/69ad9d6092f1ff32536726e4dd945e306bc1b73d/specifications/standard-raft/RaftWithReconfigAddRemove.tla)
- [Immutable source documentation](https://github.com/Vanlightly/raft-tlaplus/blob/69ad9d6092f1ff32536726e4dd945e306bc1b73d/README.md)
- [Immutable source documentation](https://github.com/Vanlightly/raft-tlaplus/blob/69ad9d6092f1ff32536726e4dd945e306bc1b73d/specifications/standard-raft/README.md)
- [Pinned source repository](https://github.com/Vanlightly/raft-tlaplus/tree/69ad9d6092f1ff32536726e4dd945e306bc1b73d)
