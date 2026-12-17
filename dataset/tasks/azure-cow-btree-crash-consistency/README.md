# Azure CoW B+tree crash consistency

## Summary

This source Microsoft/Azure model specifies crash consistency for a
copy-on-write B+tree metadata layer without a WAL or fsync. It models dual
metadata pages, checksummed leaves, inflight writes, independently clean,
torn, or dropped writes, reboot recovery, and leaf-scan rebuilding.

## Why selected

It is the strongest fit in this batch for persistent/recoverable concurrency:
the task requires exact reasoning about partial persistence and recovery from
torn writes, not just process restart. Its committed configuration exhausts a
nontrivial state space while remaining practical for early evaluation.

Taxonomy caveat: this is crash-consistent storage-engine metadata rather than a
canonical recoverable lock-free object.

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

The package pins `https://github.com/Azure/unbounded` at revision `158bc99c9084edfb9135fc25375a623c2e46e00b`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned source root](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/copy-on-write/CowBtreeCrash.tla)
- [Pinned source configuration](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/copy-on-write/CowBtreeCrash.cfg)
- [Pinned storage documentation](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/README.md)
- [Pinned MIT license](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/LICENSE)
