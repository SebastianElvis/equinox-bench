# Asynchronous Termination Abstraction

## What it is

The high-level asynchronous termination-detection abstraction refined by Safra's EWD998 algorithm.

## Why it is chosen

It isolates the semantic contract for asynchronous detection and makes the benchmark distinguish an abstract problem statement from a concrete token protocol.

## References

- [Immutable upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd998/AsyncTerminationDetection.tla)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd998/EWD998.pdf)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd998/EWD998ChanTrace.md)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd998/README.Rmd)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd998/README.md)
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
