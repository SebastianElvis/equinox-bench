# KayaDB WAL crash recovery

## Summary

This upstream model captures a bounded write-ahead log, volatile appends,
fsync-and-ack, crash, and reconstruction of the durable prefix. Its central
contract is that every acknowledged record appears in the recovered prefix.

## Why selected

The model is compact but executable and directly tied to a storage
implementation. It provides a useful anchor task for distinguishing
acknowledged durability from merely appended state and for checking that a
candidate models volatile loss at crash.

Taxonomy caveat: this is single-node storage WAL recovery rather than a
shared-memory recoverable data structure. The source is provisional because an
unrelated later repository commit credits Claude, although the model file
itself is human-attributed.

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
| `semantic_validation` | `unknown` | semantic validation evidence is incomplete. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `semantic_validation` is `unknown`: semantic validation evidence is incomplete.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The package pins `https://github.com/Tuntii/KayaDB` at revision `4fcf14761e803a53223f40a36ac131dce831cb9c`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned upstream root](https://github.com/Tuntii/KayaDB/blob/4fcf14761e803a53223f40a36ac131dce831cb9c/spec/specs/wal/WalCrash.tla)
- [Pinned upstream configuration](https://github.com/Tuntii/KayaDB/blob/4fcf14761e803a53223f40a36ac131dce831cb9c/spec/specs/wal/WalCrash.cfg)
- [Pinned project documentation](https://github.com/Tuntii/KayaDB/blob/4fcf14761e803a53223f40a36ac131dce831cb9c/README.md)
- [Pinned Apache-2.0 license](https://github.com/Tuntii/KayaDB/blob/4fcf14761e803a53223f40a36ac131dce831cb9c/LICENSE-APACHE)
