# EWD 426 Self-Stabilizing Token Ring

## What it is

This package imports the official TLA+ Examples specification of Dijkstra's self-stabilizing token-ring algorithm. It begins from arbitrary counter values and requires weak fairness to converge to a unique-token regime.

## Why it is chosen

It adds a classic topology-sensitive coordination protocol with a temporal stabilization obligation, rather than another spanning-tree or membership model. Arbitrary initial corruption and eventual convergence make it especially useful for evaluating liveness formalization.

## References

- [Immutable upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd426/TokenRing.tla)
- [Immutable upstream exhaustive configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd426/TokenRing.cfg)
- [Immutable official family manifest](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd426/manifest.json)
- [EWD 426 manuscript](https://www.cs.utexas.edu/~EWD/transcriptions/EWD04xx/EWD426.html)
- [Pinned official Examples family](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd426)

## Artifact and prompt status

The importer copied and hashed the root, configuration, manifest, dependency closure, and license byte-for-byte. SANY succeeds under TLA+ Tools 1.7.4; the upstream configuration's newer `ALIAS` directive is not accepted by the pinned TLC release. Package status remains `imported`.
