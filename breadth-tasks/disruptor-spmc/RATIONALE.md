# disruptor-spmc

## What it is

The single-producer, multiple-consumer LMAX Disruptor ring-buffer protocol.

## Why it is chosen

It is a production-inspired concurrent data structure whose sequence coordination must prevent producer-consumer data races.

## References

- [Upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/Disruptor_SPMC.tla)
- [Upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/README.md)
- [Upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/manifest.json)
- [Pinned upstream repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt derivation

The importer copied the executable root, its complete locally resolved TLA+
dependency closure, every declared checker configuration and document, and the
upstream license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest
for every copied file.

Package status: `imported`: the upstream artifact is preserved and validated, but the declared prose does not yet provide a sufficiently complete operational description for an NL-to-TLA+ prompt.
