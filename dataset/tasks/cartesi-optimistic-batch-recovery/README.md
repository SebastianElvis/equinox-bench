# Cartesi optimistic batch recovery

## Summary

This source historical model explores an optimistic alternative that keeps
serving while L1 inclusion and recovery interleave. It exposes the zombie
batch counterexample that motivated Silver-only staleness detection and the
eventual move to preemptive recovery.

## Why selected

This is a genuine source behavior variant, not a paraphrase: concurrent
service, wallet-nonce competition, recovery, and scheduler processing coexist
in the transition system. Pairing it with the preemptive design tests whether
agents capture the operational difference between two closely related
recovery strategies.

Taxonomy caveat: this is a distributed sequencer recovery protocol rather than
shared-memory recoverability. It is counted as one of the benchmark's allowed
genuinely different behavior variants.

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

The package pins `https://github.com/cartesi/sequencer` at revision `6dc4f59615830943f9f56e01005ca8f062e81171`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned source root](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/docs/recovery/history/optimistic.tla)
- [Pinned source configuration](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/docs/recovery/history/optimistic.cfg)
- [Pinned variant rationale and counterexample](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/docs/recovery/history/README.md)
- [Pinned Apache-2.0 license](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/LICENSE)
