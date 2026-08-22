# one-shot-chain-replication

## Summary

This is an executable model of one client writing one value through a
crash-stop server chain. It models FIFO channels, local failure views, retry,
forwarding, and completion at the chain tail.

## Why selected

The model combines replication, failures, changing topology, and client retry
in 36,774 reachable states. The source project supplies the complete state
machine, exact finite config, safety invariant, prose, and license. We add no
protocol behavior, bounds, or properties.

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

The package pins `https://github.com/danwt/demo-chain-replication` at revision `fafaf3581629a9675396a4d0a3bca2cb02aa3478`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned repository](https://github.com/danwt/demo-chain-replication/tree/fafaf3581629a9675396a4d0a3bca2cb02aa3478)
- [Executable model](https://github.com/danwt/demo-chain-replication/blob/fafaf3581629a9675396a4d0a3bca2cb02aa3478/spec.tla)
- [TLC configuration](https://github.com/danwt/demo-chain-replication/blob/fafaf3581629a9675396a4d0a3bca2cb02aa3478/spec.cfg)
- [Protocol notes](https://github.com/danwt/demo-chain-replication/blob/fafaf3581629a9675396a4d0a3bca2cb02aa3478/README.md)
- [GPL-3.0 license](https://github.com/danwt/demo-chain-replication/blob/fafaf3581629a9675396a4d0a3bca2cb02aa3478/LICENSE)

The source importer copied every source file byte-for-byte. The prompt only
paraphrases the pinned source and keeps its public names.
