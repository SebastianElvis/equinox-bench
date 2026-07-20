# dijkstra-mutual-exclusion

## What it is

Dijkstra's classic mutual-exclusion algorithm under the upstream liveness model.

## Why it is chosen

It contributes a distinct foundational lock protocol with an exact Toolbox-generated checker scope and both safety and deadlock-freedom checks.

## References

- [Upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/dijkstra-mutex/DijkstraMutex.toolbox/LSpec-model/MC.tla)
- [Upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/dijkstra-mutex/manifest.json)
- [Pinned upstream repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt derivation

The importer copied the executable root, its complete locally resolved TLA+
dependency closure, every declared checker configuration and document, and the
upstream license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest
for every copied file.

Package status: `prompt_ready`: the prompt states the exact entry protocol,
shared-memory semantics, alternative noncritical-section fairness, safety,
deadlock freedom, and non-guaranteed starvation freedom.
