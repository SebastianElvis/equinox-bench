# simplified-fast-paxos

## What it is

Specify Fast Paxos with a unique coordinator and stable acceptor storage,
including fast-ballot decisions and classic-round collision resolution.

## Why it is chosen

It adds a distinct Paxos-family quorum protocol whose fast/classic quorum
interaction and collision rule are substantially harder than ordinary Paxos.

## References

- [Upstream protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SimplifiedFastPaxos/FastPaxos.tla)
- [Upstream prose used for the semantic prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SimplifiedFastPaxos/README.md)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt derivation

The importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest for
every copied file.

The structured prompt is a faithful prose paraphrase of the assumptions,
fast-round actions, collision-resolution rule, inherited classic phase-2
behavior, fairness, and properties documented in the immutable upstream
`FastPaxos.tla` and `Paxos.tla` comments. It contains no copied TLA+
expressions; only the separately declared observable API preserves exact
names.

Package status: `prompt_ready`. The two source modules document every modeled
phase and quorum guard in operational prose.
