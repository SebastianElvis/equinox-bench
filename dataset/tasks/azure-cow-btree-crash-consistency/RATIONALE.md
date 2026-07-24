# Azure CoW B+tree crash consistency

## Summary

This upstream Microsoft/Azure model specifies crash consistency for a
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

The package pins `https://github.com/Azure/unbounded` at revision `158bc99c9084edfb9135fc25375a623c2e46e00b`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned upstream root](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/copy-on-write/CowBtreeCrash.tla)
- [Pinned upstream configuration](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/copy-on-write/CowBtreeCrash.cfg)
- [Pinned storage documentation](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/README.md)
- [Pinned MIT license](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/LICENSE)
