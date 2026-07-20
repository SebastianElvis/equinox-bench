# Spanning Algorithm Checker

## What it is

The finite TLC checker for the upstream distributed spanning algorithm artifact.

## Why it is chosen

It provides an independently maintained spanning-protocol lineage and exercises message-driven topology construction under bounded exhaustive checking.

## References

- [Immutable upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/spanning/MC_spanning.tla)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/spanning/README.md)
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
