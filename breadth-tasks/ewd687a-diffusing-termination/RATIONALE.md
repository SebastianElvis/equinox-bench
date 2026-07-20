# EWD 687a Diffusing-Computation Termination

## What it is

This package imports the official TLA+ Examples model-checking instance of Dijkstra and Scholten's signaling scheme for detecting termination of a diffusing computation over a directed graph.

## Why it is chosen

It adds a classic termination-detection lineage distinct from ring-token and snapshot-based algorithms. Per-edge message and acknowledgement accounting makes it sensitive to missing signals and premature termination claims.

## References

- [Immutable upstream model-checking root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd687a/MCEWD687a.tla)
- [Immutable upstream protocol module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd687a/EWD687a.tla)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd687a/README.md)
- [EWD 687a manuscript](https://www.cs.utexas.edu/~EWD/transcriptions/EWD06xx/EWD687a.html)
- [Pinned official Examples corpus](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd687a)

## Artifact and prompt status

The importer copied and hashed the root, dependency closure, configuration, documentation, and licenses byte-for-byte. The graph library is pinned from the official TLA+ CommunityModules repository because the protocol uses its `Transpose` operator. SANY succeeds under TLA+ Tools 1.7.4; TLC reaches states but encounters an upstream non-enumerable-sequence predicate. Package status remains `imported`.
