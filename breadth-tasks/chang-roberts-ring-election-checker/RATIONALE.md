# Chang Roberts Ring Election Checker

## What it is

A finite TLC checker for the Chang-Roberts leader-election algorithm on a unidirectional ring with unique process identifiers.

## Why it is chosen

It is a classic distributed-election anchor with explicit correctness and liveness obligations and a compact but nontrivial message-passing state space.

## References

- [Immutable upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/chang_roberts/MCChangRoberts.tla)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/chang_roberts/README.md)
- [Pinned upstream repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt status

The repository's existing breadth importer copied the executable root, its
locally resolved TLA+ dependency closure, all selected upstream TLC
configurations, the cited upstream documentation, and the MIT license
byte-for-byte. `breadth-task.yaml` records the immutable commit and SHA-256
digest of every copied file.

The structured prompt is a faithful prose paraphrase of the algorithm,
transition, fairness, and property comments in the immutable upstream
`ChangRoberts.tla` dependency and the linked README. It contains no copied
TLA+ expressions; only the separately declared observable API preserves exact
names.

Package status: `prompt_ready`. The source comments describe initialization,
every message-handling branch, weak fairness, correctness, and liveness
completely enough for independent reconstruction.
