# Cartesi preemptive batch recovery

## Summary

This upstream model specifies the production recovery design for stale
sequencer batches: stop service, resolve wallet-nonce uncertainty, synchronize
the L1 view, cascade-invalid the doomed suffix, and open a replacement batch
at the scheduler's expected nonce.

## Why selected

The source is implementation-linked and exceptionally well documented. Its
interactions among local batch state, L1 inclusion, scheduler acceptance,
nonce poisoning, flushing, and recovery make it a difficult multi-phase
formalization target.

Taxonomy caveat: this is a distributed sequencer recovery protocol, not
shared-memory recoverability. The finite model intentionally has terminal
behaviors, so upstream documents running TLC with deadlock checking disabled.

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
| `bounded_execution` | `not_satisfied` | the recorded bounded execution did not pass. |
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `unknown` | semantic validation evidence is not present. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the recorded bounded execution did not pass.
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: semantic validation evidence is not present.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The package pins `https://github.com/cartesi/sequencer` at revision `6dc4f59615830943f9f56e01005ca8f062e81171`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned upstream root](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/docs/recovery/preemptive.tla)
- [Pinned upstream configuration](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/docs/recovery/preemptive.cfg)
- [Pinned recovery design](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/docs/recovery/README.md)
- [Pinned Apache-2.0 license](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/LICENSE)
