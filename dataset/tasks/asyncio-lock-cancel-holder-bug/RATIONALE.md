# asyncio-lock-cancel-holder-bug

## Summary

The first historical Python asyncio lock model, including cancellation of a lock holder.

## Why selected

It is grounded in a real implementation revision and preserves a documented deadlocking behavior as an intentional semantic target.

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
| `semantic_validation` | `satisfied` | the semantic contract passed exact bidirectional source identity. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the recorded bounded execution did not pass.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The importer copied the executable root, its complete locally resolved TLA+
dependency closure, every declared checker configuration and document, and the
upstream license byte-for-byte. `task.yaml` records a SHA-256 digest
for every copied file.

Package status: `prompt_ready`: the semantic prompt is grounded in the linked upstream prose; its observable-interface block was mechanically transcribed from the imported root and checker configuration.

**References.**

- [Upstream executable root](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/asyncio-lock/step1.tla)
- [Upstream documentation](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/asyncio-lock/README.md)
- [Pinned upstream repository](https://github.com/Alexander-N/tla-specs/tree/e17070a97205ced3b306bfb80268517781578b7c)
