# one-shot-chain-replication

## Summary

This is an executable model of one client writing one value through a
crash-stop server chain. It models FIFO channels, local failure views, retry,
forwarding, and completion at the chain tail.

## Why selected

The model combines replication, failures, changing topology, and client retry
in 36,774 reachable states. The upstream project supplies the complete state
machine, exact finite config, safety invariant, prose, and license. We add no
protocol behavior, bounds, or properties.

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

The package pins `https://github.com/danwt/demo-chain-replication` at revision `fafaf3581629a9675396a4d0a3bca2cb02aa3478`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned repository](https://github.com/danwt/demo-chain-replication/tree/fafaf3581629a9675396a4d0a3bca2cb02aa3478)
- [Executable model](https://github.com/danwt/demo-chain-replication/blob/fafaf3581629a9675396a4d0a3bca2cb02aa3478/spec.tla)
- [TLC configuration](https://github.com/danwt/demo-chain-replication/blob/fafaf3581629a9675396a4d0a3bca2cb02aa3478/spec.cfg)
- [Protocol notes](https://github.com/danwt/demo-chain-replication/blob/fafaf3581629a9675396a4d0a3bca2cb02aa3478/README.md)
- [GPL-3.0 license](https://github.com/danwt/demo-chain-replication/blob/fafaf3581629a9675396a4d0a3bca2cb02aa3478/LICENSE)

The importer copied every upstream file byte-for-byte. The prompt only
paraphrases the pinned source and keeps its public names.
