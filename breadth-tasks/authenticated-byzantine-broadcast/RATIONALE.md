# authenticated-byzantine-broadcast

## What it is

Specify Byzantine broadcast in the authenticated-broadcast simulation lineage. Model Byzantine participants and preserve correctness, relay, and unforgeability.

## Why it is chosen

It isolates broadcast semantics and authentication-sensitive properties, with both normal-broadcast and no-broadcast upstream configurations.

## References

- [Upstream protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastByz/bcastByz.tla)
- [Upstream prose used for the semantic prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastByz/README.md)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt derivation

The importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest for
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
