# Synchronous Termination Apalache Instance

## What it is

The upstream Apalache-annotated instance of the synchronous termination-detection abstraction.

## Why it is chosen

It is a separately executable typed variant of the abstract contract and helps measure robustness across exact upstream presentations.

## References

- [Immutable upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd840/APSyncTerminationDetection.tla)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd840/README.md)
- [Pinned upstream repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt status

The repository's existing breadth importer copied the executable root, its
locally resolved TLA+ dependency closure, all selected upstream TLC
configurations, the cited upstream documentation, and the MIT license
byte-for-byte. `breadth-task.yaml` records the immutable commit and SHA-256
digest of every copied file.

Package status: `imported`. No `PROMPT.md` is included because the local
upstream prose and metadata have not yet been independently certified as a
complete operational natural-language specification. Promotion to
`prompt_ready` requires source-grounded prompt curation; the executable TLA+
artifact itself must not be used as hidden prose.
