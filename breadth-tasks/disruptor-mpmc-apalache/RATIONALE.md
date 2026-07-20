# Disruptor Mpmc Apalache

## What it is

The upstream Apalache-oriented instance of the Disruptor multi-producer, multi-consumer ring-buffer protocol.

## Why it is chosen

It contributes a typed checker presentation of a production-inspired concurrent data structure with multiple producers and consumers.

## References

- [Immutable upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/APDisruptor_MPMC.tla)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/README.md)
- [Pinned upstream repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt status

The repository's existing breadth importer copied the executable root, its
locally resolved TLA+ dependency closure, all selected upstream TLC
configurations, the cited upstream documentation, and the MIT license
byte-for-byte. `breadth-task.yaml` records the immutable commit and SHA-256
digest of every copied file.

Package status: `prompt_ready`. `PROMPT.md` specifies producer claims,
publication gaps, parity publication, multicast reader cursors, split slot
access, fairness, and data-race obligations from the pinned artifact.
