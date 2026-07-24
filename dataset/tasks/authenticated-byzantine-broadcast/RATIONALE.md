# authenticated-byzantine-broadcast

## Summary

Specify Byzantine broadcast in the authenticated-broadcast simulation lineage. Model Byzantine participants and preserve correctness, relay, and unforgeability.

## Why selected

It isolates broadcast semantics and authentication-sensitive properties, with both normal-broadcast and no-broadcast upstream configurations.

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
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `unknown` | semantic validation evidence is not present. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: semantic validation evidence is not present.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `task.yaml` records a SHA-256 digest for
every copied file.

The historical proof-oriented root also imports modules maintained outside
the Examples directory. The executable closure therefore uses the repository's
already standardized immutable providers: [CommunityModules at
`a20cc8e`](https://github.com/tlaplus/CommunityModules/tree/a20cc8eb2ee6e7140848ca511040cf283e9d7256)
for `Functions`, `Folds`, and `FunctionTheorems`, and [TLAPM at
`fd3988f`](https://github.com/tlaplus/tlapm/tree/fd3988fc4e930565e0fa118158055448673dbcd2/library)
for the proof-library modules. Their licenses, source paths, revisions, and
byte-level hashes are all recorded in the task manifest.

The structured prompt is a faithful prose paraphrase of the model,
authentication abstraction, thresholds, transition branches, fairness, and
properties documented in the immutable upstream `bcastByz.tla` comments and
the linked README. It contains no copied TLA+ expressions; only the separately
declared observable API preserves exact names.

Package status: `prompt_ready`. The source commentary explains all four local
reaction branches and the Byzantine-message boundary in enough detail for
independent reconstruction.

**References.**

- [Upstream protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastByz/bcastByz.tla)
- [Upstream prose used for the semantic prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastByz/README.md)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
