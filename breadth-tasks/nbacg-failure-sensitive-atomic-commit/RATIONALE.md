# Failure-sensitive non-blocking atomic commit

## What it is

This task models asynchronous non-blocking atomic commitment with binary
votes, clean crashes, and local failure-detector values. Processes send their
votes, receive abstract vote counts, and decide commit or abort.

## Why it is chosen

The task combines atomic-commit safety, validity, termination, failures, a
failure detector, asynchronous messages, and weak fairness. The official
finite TLC configuration checks a type invariant and four temporal properties
over almost 25,000 distinct states. It is therefore a ready upstream semantic
contract rather than a hand-written benchmark model.

## References

- [Immutable upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/nbacg_guer01/nbacg_guer01.tla)
- [Immutable upstream TLC configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/nbacg_guer01/nbacg_guer01.cfg)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/nbacg_guer01/README.md)
- [Original Information Processing Letters paper](https://doi.org/10.1016/S0020-0190(00)00204-1)
- [Pinned upstream repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt status

The breadth importer copied the executable root, the upstream TLC
configuration, the upstream documentation, and the MIT license byte-for-byte.
`breadth-task.yaml` records the immutable commit and SHA-256 digest of every
copied file. `PROMPT.md` describes the source model in natural language and
keeps the source operator and variable names needed by the observable API.
