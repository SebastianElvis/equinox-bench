# Azure Bufferpool Wake-Before-Release Wedge

## Summary

This task uses Azure unbounded-storage's executable single-flight buffer-pool
model with both of its cancellation cleanup constants set to false. A cancelled
leader wakes a parked subscriber while detaching, but not releasing, its page.
The subscriber can take over the slot, move it back to Loading, and wait for a
page that cannot become free because orphan draining requires a terminal slot.
The model therefore preserves its ownership invariants while exposing a
source-defined liveness failure.

## Why selected

The task is a genuine behavior variant rather than a paraphrase: the source
transition system defines the Boolean controls, both branches, the orphan
bucket, the terminal drain guard, and the resulting blocked successor. Fixing
the controls to false changes admitted behavior and the expected
`WaiterLiveness` verdict while reusing the same source bytes. It is useful for
testing whether an NL-to-TLA+ agent can represent a deliberately faulty
cancellation/recovery ordering without silently repairing it or confusing
safety with liveness.

This is classified as recoverable concurrency because cancellation interrupts
a single-flight load and a subscriber takes over the operation. It does not
claim persistent-memory behavior.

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
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
<!-- tlacurator:gaps:end -->

## Source record

All imported files are byte-for-byte copies of the existing
`azure-bufferpool-singleflight-recovery` package and retain their SHA-256
pins and Microsoft's MIT license. No TLA+ transition, configuration, or
documentation byte was authored or modified for this variant. The committed
source configuration uses the true/true reference setting; the structured
prompt fixes the source-defined false/false behavior, and private evaluation
must supply corresponding constants and expect the documented liveness
counterexample.

**References.**

- [Immutable source executable root](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/bufferpool-singleflight/BufferpoolSingleflight.tla)
- [Immutable source TLC configuration](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/bufferpool-singleflight/BufferpoolSingleflight.cfg)
- [Immutable unbounded-storage documentation](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/README.md)
- [Pinned MIT license](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/LICENSE)
- [source pull request authored by Jordan Olshevski](https://github.com/Azure/unbounded/pull/193)
- [Pinned source repository](https://github.com/Azure/unbounded/tree/158bc99c9084edfb9135fc25375a623c2e46e00b)
