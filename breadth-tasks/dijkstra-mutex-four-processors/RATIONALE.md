# Dijkstra Mutex Four Processors

## What it is

The upstream four-processor safety checker for Dijkstra's mutual-exclusion algorithm.

## Why it is chosen

It is a classic shared-memory concurrency anchor with asymmetric process roles and a bounded configuration maintained by the upstream artifact.

## References

- [Immutable upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/dijkstra-mutex/DijkstraMutex.toolbox/Safety-4-processors/MC.tla)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/dijkstra-mutex/manifest.json)
- [Pinned upstream repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt status

The repository's existing breadth importer copied the executable root, its
locally resolved TLA+ dependency closure, all selected upstream TLC
configurations, the cited upstream documentation, and the MIT license
byte-for-byte. `breadth-task.yaml` records the immutable commit and SHA-256
digest of every copied file.

Package status: `prompt_ready`. `PROMPT.md` states the shared flags, favored
process, decomposed contention and scan steps, per-process fairness, and
mutual-exclusion obligation from the pinned artifact.
