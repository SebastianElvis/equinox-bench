# Disruptor Spmc Apalache

## What it is

The upstream Apalache-oriented instance of the Disruptor single-producer, multi-consumer ring-buffer protocol.

## Why it is chosen

It is a genuine concurrency variant that changes producer coordination while retaining competing consumers and bounded-ring sequencing.

## References

- [Immutable upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/APDisruptor_SPMC.tla)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/README.md)
- [Pinned upstream repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt status

The repository's existing breadth importer copied the executable root, its
locally resolved TLA+ dependency closure, all selected upstream TLC
configurations, the cited upstream documentation, and the MIT license
byte-for-byte. `breadth-task.yaml` records the immutable commit and SHA-256
digest of every copied file.

Package status: `prompt_ready`. `PROMPT.md` states the single-producer cursor,
multicast reader progression, ring-wrap guard, split slot access, fairness,
and data-race obligations from the pinned artifact.
