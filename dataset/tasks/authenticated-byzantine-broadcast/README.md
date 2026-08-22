# authenticated-byzantine-broadcast

## Summary

Specify Byzantine broadcast in the authenticated-broadcast simulation lineage. Model Byzantine participants and preserve correctness, relay, and unforgeability.

## Why selected

It isolates broadcast behavior and authentication-sensitive properties, with both normal-broadcast and no-broadcast source configurations.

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
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `bounded_behavior_comparison` | `unknown` | the bounded behavior comparison record is stale. |
| `task_definition` | `not_satisfied` | the current prompt-to-source audit is not_satisfied. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_behavior_comparison` is `unknown`: the bounded behavior comparison record is stale.
- `task_definition` is `not_satisfied`: the current prompt-to-source audit is not_satisfied.
<!-- tlacurator:gaps:end -->

## Source record

The source importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `hidden-eval-data/manifest.yaml` records a SHA-256 digest for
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
properties documented in the immutable source `bcastByz.tla` comments and
the linked README. It contains no copied TLA+ expressions; only the separately
declared observable API preserves exact names.

Package status: `prompt_ready`. The source commentary explains all four local
reaction branches and the Byzantine-message boundary in enough detail for
independent reconstruction.

**References.**

- [source protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastByz/bcastByz.tla)
- [source prose used for the behavior prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastByz/README.md)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
