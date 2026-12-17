# KayaDB WAL crash recovery

## Summary

This source specification captures a bounded write-ahead log, volatile appends,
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

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement `task-input/interface.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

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
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
<!-- tlacurator:gaps:end -->

## Source record

The package pins `https://github.com/Tuntii/KayaDB` at revision `4fcf14761e803a53223f40a36ac131dce831cb9c`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned source root](https://github.com/Tuntii/KayaDB/blob/4fcf14761e803a53223f40a36ac131dce831cb9c/spec/specs/wal/WalCrash.tla)
- [Pinned source configuration](https://github.com/Tuntii/KayaDB/blob/4fcf14761e803a53223f40a36ac131dce831cb9c/spec/specs/wal/WalCrash.cfg)
- [Pinned project documentation](https://github.com/Tuntii/KayaDB/blob/4fcf14761e803a53223f40a36ac131dce831cb9c/README.md)
- [Pinned Apache-2.0 license](https://github.com/Tuntii/KayaDB/blob/4fcf14761e803a53223f40a36ac131dce831cb9c/LICENSE-APACHE)
