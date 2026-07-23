# Byzantine Paxos consistency proof model

## What it is

This executable root composes Byzantine Paxos consistency reasoning with the upstream Paxos consensus proof structure.

## Why it is chosen

It contributes a difficult multi-module Byzantine safety task rather than a simplified curator-written protocol.

## References

- [Immutable executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/BPConProof.tla)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/README.md)
- [Pinned TLAPM proof-library provider](https://github.com/tlaplus/tlapm/tree/fd3988fc4e930565e0fa118158055448673dbcd2/library)
- [Pinned TLA+ CommunityModules provider](https://github.com/tlaplus/CommunityModules/tree/a20cc8eb2ee6e7140848ca511040cf283e9d7256/modules)
- [Pinned TLA+ Examples revision](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt status

The artifact importer copied the complete locally resolved dependency closure, declared configurations, documentation, and all source-specific license files byte-for-byte. Any nested modules remain in their authoritative primary source files.

Package status: `prompt_ready`. The Byzantine Paxos operational reconstruction
is grounded in the pinned, extensively documented module. Hidden semantic
tests are not yet attached.
