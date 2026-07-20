# crash-fault-folklore-broadcast

## What it is

Specify reliable broadcast under clean process crashes in the Chandra-Toueg failure-detector lineage. Preserve correctness, relay, and unforgeability.

## Why it is chosen

It contrasts crash-fault broadcast with the Byzantine broadcast tasks while retaining closely comparable correctness obligations.

## References

- [Upstream protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastFolklore/APbcastFolklore.tla)
- [Upstream prose used for the semantic prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastFolklore/README.md)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt derivation

The importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest for
every copied file.

The structured prompt is a faithful prose paraphrase of the model, clean-
crash behavior, receive abstraction, reactions, fairness, and properties
documented in the immutable upstream `bcastFolklore.tla` comments and linked
README. It contains no copied TLA+ expressions; only the separately declared
observable API preserves exact names.

Package status: `prompt_ready`. The source commentary operationally describes
initialization and every transition, including the receive update that
precedes each selected process reaction.
