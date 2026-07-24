# TCP connection establishment and lifecycle coordination

## What it is

This artifact models two TCP endpoints coordinating connection establishment,
reset, and orderly close through FIFO message queues. The executable root is
the upstream finite model-checking wrapper; it specializes the reusable TCP
state-machine module to one active open between two peers.

## Why it is chosen

Connection lifecycle is a compact coordination and topology-management
lineage: two independently evolving endpoints must agree on the establishment
and teardown of their shared logical connection despite messages in flight.
The committed configuration checks a nontrivial agreement invariant and a
progress property, and the upstream manifest records a complete exhaustive
run. This treats lifecycle coordination as category-compatible with
`reconfiguration_topology_coordination`.

## References

- [Immutable executable wrapper](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/tcp/MCtcp.tla)
- [Immutable protocol module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/tcp/tcp.tla)
- [Immutable original TLC configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/tcp/MCtcp.cfg)
- [Immutable upstream artifact manifest](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/tcp/manifest.json)
- [Pinned TLA+ Examples revision](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
- [Pinned CommunityModules provider](https://github.com/tlaplus/CommunityModules/tree/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2)
- [RFC 9293](https://www.rfc-editor.org/rfc/rfc9293)

## Artifact and prompt derivation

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
