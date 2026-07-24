# DFINITY governance and ledger

## Summary

A PlusCal-derived model of concurrent calls between the Internet Computer
governance and ledger canisters.

## Why selected

It provides a mature, large transaction workflow with many interleaving
process types and an upstream TLC configuration.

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

The importer copied the root, dependency closure, configuration,
documentation, and license byte-for-byte. SANY succeeds. The primary
configuration exceeds the short smoke limit, but the operational
reconstruction is complete, so the package is `prompt_ready`. Hidden semantic
tests are not yet attached.

**References.**

- [Executable root](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/governance-ledger/Governance_TLC.tla)
- [PlusCal-derived protocol module](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/governance-ledger/Governance.tla)
- [TLC configuration](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/governance-ledger/Governance.cfg)
- [Pinned repository](https://github.com/dfinity/formal-models/tree/09151cf5ea555afe62c5055b4188cfc54c7f98bf)
- [Apache-2.0 license](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/LICENSE)
