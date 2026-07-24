# TCP connection establishment and lifecycle coordination

## Summary

This artifact models two TCP endpoints coordinating connection establishment,
reset, and orderly close through FIFO message queues. The executable root is
the upstream finite model-checking wrapper; it specializes the reusable TCP
state-machine module to one active open between two peers.

## Why selected

Connection lifecycle is a compact coordination and topology-management
lineage: two independently evolving endpoints must agree on the establishment
and teardown of their shared logical connection despite messages in flight.
The committed configuration checks a nontrivial agreement invariant and a
progress property, and the upstream manifest records a complete exhaustive
run. This treats lifecycle coordination as category-compatible with
`reconfiguration_topology_coordination`.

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
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
| `semantic_validation` | `unknown` | semantic validation evidence is incomplete. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `semantic_validation` is `unknown`: semantic validation evidence is incomplete.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The breadth importer copied the model-checking root, its TCP protocol module,
the complete externally resolved CommunityModules closure, the committed TLC
configuration, artifact manifest, and both source-specific licenses
byte-for-byte. The task manifest records an upstream path, source identity,
and SHA-256 digest for every copied file.

The structured prompt paraphrases the pinned modules' state domains, FIFO
message abstraction, user and protocol transition families, reset handling,
fairness, finite wrapper constraints, invariant, and liveness property. It
does not reproduce source expressions; only the observable interface retains
exact names.

Package status: `prompt_ready`. Hidden semantic tests are not yet attached.

**References.**

- [Immutable executable wrapper](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/tcp/MCtcp.tla)
- [Immutable protocol module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/tcp/tcp.tla)
- [Immutable original TLC configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/tcp/MCtcp.cfg)
- [Immutable upstream artifact manifest](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/tcp/manifest.json)
- [Pinned TLA+ Examples revision](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
- [Pinned CommunityModules provider](https://github.com/tlaplus/CommunityModules/tree/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2)
- [RFC 9293](https://www.rfc-editor.org/rfc/rfc9293)
