# Azure Bufferpool Single-Flight Recovery

## Summary

This package imports Azure unbounded-storage's executable bufferpool model. Concurrent clients contend for logical pages, one client becomes the single-flight I/O leader, followers park, and cancellation invokes a cleanup guard that resets leadership and wakes a successor. The state machine also tracks free pages, slot-owned pages, temporarily orphaned pages, consumer holds, and pending write-back.

## Why selected

The model is an honest recoverable-concurrency task: leader cancellation is the failure event, another client takes over the interrupted operation, and the physical-page lifecycle must remain conservative across that recovery handoff. It tests cancellation cleanup, takeover, FIFO waiter service, and no-lost/no-double-free ownership. It does not claim persistent-memory semantics.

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
| `bounded_execution` | `not_satisfied` | the recorded bounded execution did not pass. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
| `semantic_validation` | `unknown` | semantic validation evidence is incomplete. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the recorded bounded execution did not pass.
- `semantic_validation` is `unknown`: semantic validation evidence is incomplete.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The root and configuration were introduced in the upstream repository by Jordan Olshevski in pull request 193. The audited files contain no LLM-generation or co-authorship marker, and the package preserves Microsoft's MIT license. All imported files are copied byte-for-byte and SHA-256 pinned. The committed configuration passes TLA+ Tools 1.7.4 with 11,518 distinct states, so package status is `smoke_validated`; prompt certification remains pending.

**References.**

- [Immutable upstream executable root](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/bufferpool-singleflight/BufferpoolSingleflight.tla)
- [Immutable upstream TLC configuration](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/bufferpool-singleflight/BufferpoolSingleflight.cfg)
- [Immutable unbounded-storage documentation](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/README.md)
- [Upstream pull request authored by Jordan Olshevski](https://github.com/Azure/unbounded/pull/193)
- [Pinned upstream repository](https://github.com/Azure/unbounded/tree/158bc99c9084edfb9135fc25375a623c2e46e00b)
