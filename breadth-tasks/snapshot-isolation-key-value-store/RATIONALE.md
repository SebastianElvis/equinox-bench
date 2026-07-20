# snapshot-isolation-key-value-store

## What it is

Specify a key-value store that offers snapshot isolation. The model must capture the store and its snapshot behavior and support checking snapshot-isolation safety; serializability is deliberately stronger than the behavior promised by the source.

## Why it is chosen

It exercises transactional storage semantics and a meaningful snapshot-isolation-versus-serializability distinction with several upstream bounded configurations.

## References

- [Upstream protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/KeyValueStore/MCKVS.tla)
- [Upstream prose used for the semantic prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/KeyValueStore/README.md)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt derivation

The importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest for
every copied file.

The semantic paragraph in `prompt.md` is derived only from the linked upstream
prose. No TLA+ comments or executable expressions were used to author that
paragraph. The Observable Interface was mechanically extracted after import:

- constants: `Key, Val, TxId`
- variables: `store, tx, snapshotStore, written, missed`
- detected Init/Next/Spec-family definitions: `Init, Next, Spec`
- checker entry points: `SPECIFICATION Spec`

Package status: `imported`: the byte-preserving artifact is validated, but the local upstream prose is too terse for a complete operational NL task. `prompt.md` is only a source-grounded draft and must be enriched from the linked paper or project documentation before promotion.
