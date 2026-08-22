# cigarette-smokers-synchronization

## Summary

Specify the cigarette-smokers synchronization problem, coordinating an agent and smokers so that the participant whose missing ingredient is supplied can proceed.

## Why selected

It is a classic synchronization problem with nondeterministic coordination and an source executable PlusCal/TLA+ module.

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

The source importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `hidden-eval-data/manifest.yaml` records a SHA-256 digest for
every copied file.

The behavior paragraph in `task-input/prompt.md` is derived only from the linked source
prose. No TLA+ comments or executable expressions were used to author that
paragraph. The Observable Interface was mechanically extracted after import:

- constants: `Ingredients, Offers, VARIABLE, smokers, dealer`
- variables: `smokers, dealer`
- detected Init/Next/Spec-family definitions: `FairSpec, Init, Next, Spec`
- checker entry points: `SPECIFICATION Spec`

Package status: `imported`: the imported source module is validated, but the local source documentation is too terse for a complete operational NL task. `task-input/prompt.md` is only a draft based on source documentation and must be enriched from the linked paper or project documentation before promotion.

**References.**

- [source protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/CigaretteSmokers/APCigaretteSmokers.tla)
- [source prose used for the behavior prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/CigaretteSmokers/README.md)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
