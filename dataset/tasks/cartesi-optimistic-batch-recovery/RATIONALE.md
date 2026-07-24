# Cartesi optimistic batch recovery

## Summary

This upstream historical model explores an optimistic alternative that keeps
serving while L1 inclusion and recovery interleave. It exposes the zombie
batch counterexample that motivated Silver-only staleness detection and the
eventual move to preemptive recovery.

## Why selected

This is a genuine upstream semantic variant, not a paraphrase: concurrent
service, wallet-nonce competition, recovery, and scheduler processing coexist
in the transition system. Pairing it with the preemptive design tests whether
agents capture the operational difference between two closely related
recovery strategies.

Taxonomy caveat: this is a distributed sequencer recovery protocol rather than
shared-memory recoverability. It is counted as one of the benchmark's allowed
genuinely different semantic variants.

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

- [Pinned upstream root](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/docs/recovery/history/optimistic.tla)
- [Pinned upstream configuration](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/docs/recovery/history/optimistic.cfg)
- [Pinned variant rationale and counterexample](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/docs/recovery/history/README.md)
- [Pinned Apache-2.0 license](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/LICENSE)
