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

The task is a genuine semantic variant rather than a paraphrase: the upstream
transition system defines the Boolean controls, both branches, the orphan
bucket, the terminal drain guard, and the resulting blocked successor. Fixing
the controls to false changes admitted behavior and the expected
`WaiterLiveness` verdict while reusing the same upstream bytes. It is useful for
testing whether an NL-to-TLA+ agent can represent a deliberately faulty
cancellation/recovery ordering without silently repairing it or confusing
safety with liveness.

This is classified as recoverable concurrency because cancellation interrupts
a single-flight load and a subscriber takes over the operation. It does not
claim persistent-memory semantics.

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

All imported files are byte-for-byte copies of the existing
`azure-bufferpool-singleflight-recovery` package and retain their SHA-256
pins and Microsoft's MIT license. No TLA+ transition, configuration, or
documentation byte was authored or modified for this variant. The committed
upstream configuration uses the true/true reference setting; the structured
prompt fixes the source-defined false/false semantics, and private evaluation
must supply corresponding constants and expect the documented liveness
counterexample.

**References.**

- [Immutable upstream executable root](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/bufferpool-singleflight/BufferpoolSingleflight.tla)
- [Immutable upstream TLC configuration](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/bufferpool-singleflight/BufferpoolSingleflight.cfg)
- [Immutable unbounded-storage documentation](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/README.md)
- [Pinned MIT license](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/LICENSE)
- [Upstream pull request authored by Jordan Olshevski](https://github.com/Azure/unbounded/pull/193)
- [Pinned upstream repository](https://github.com/Azure/unbounded/tree/158bc99c9084edfb9135fc25375a623c2e46e00b)
