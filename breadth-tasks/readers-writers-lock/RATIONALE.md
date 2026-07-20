# readers-writers-lock

## What it is

A readers-writers coordination protocol with concurrent readers and exclusive writers.

## Why it is chosen

It exercises asymmetric admission, waiting sets, mutual exclusion, and liveness in a maintained executable model.

## References

- [Upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ReadersWriters/MC.tla)
- [Upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ReadersWriters/manifest.json)
- [Pinned upstream repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt derivation

The importer copied the executable root, its complete locally resolved TLA+
dependency closure, every declared checker configuration and document, and the
upstream license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest
for every copied file.

Package status: `imported`: the upstream artifact is preserved and validated, but the declared prose does not yet provide a sufficiently complete operational description for an NL-to-TLA+ prompt.
