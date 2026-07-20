# Disk Paxos

## What it is

This executable model checks a disk-based Synod/Paxos protocol in which processors coordinate through quorum disks.

## Why it is chosen

It adds shared-storage consensus semantics distinct from message-only Paxos and contains a nested-module safety construction.

## References

- [Immutable executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/diskpaxos/MC_HDiskSynod.tla)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/diskpaxos/README.md)
- [Pinned TLA+ Examples revision](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt status

The artifact importer copied the complete locally resolved dependency closure, declared configurations, documentation, and all source-specific license files byte-for-byte. Any nested modules remain in their authoritative primary source files.

Package status: `imported`. The upstream prose has not yet been certified as a complete NL reconstruction prompt.
