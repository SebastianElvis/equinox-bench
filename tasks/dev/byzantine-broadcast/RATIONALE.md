# Authenticated Byzantine broadcast

## Summary

Nodes relay authenticated statements and deliver a sender's value after
observing threshold evidence. Correct and Byzantine participants are separated
explicitly, and delivery depends on sender behavior and fault bounds.

## Why selected

Byzantine broadcast makes fault and authentication assumptions semantically
visible. Threshold inequalities that differ by one, or an incorrect treatment
of faulty senders, produce plausible executable specifications with materially
different agreement and validity behavior.

## Key semantic discriminators

Only authenticated senders can contribute their own relay identity; evidence
is set-based rather than duplicate-counted; relay and delivery thresholds are
distinct; correct-sender validity differs from faulty-sender behavior; and
agreement/liveness depend on the declared fault bound. The hidden mutants
target each boundary separately.

## Provenance

This public artifact-backed task is adapted from the MIT-licensed `bcastByz`
model in the official TLA+ Examples corpus. The executable source models the
one-round asynchronous reliable-broadcast primitive in Figure 7 of Srikanth
and Toueg. The prompt makes the artifact's initial-state abstraction an
explicit transmitter action; its finite scopes, hidden properties, witnesses,
mutants, and equivalent direct-TLA+/PlusCal goldens are benchmark-specific.

## References

- [Official TLA+ Byzantine broadcast artifact](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastByz)
- [Pinned `bcastByz.tla` source](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastByz/bcastByz.tla)
- [TLA+ Examples MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md)
- [Srikanth and Toueg, Distributed Computing 1987](https://doi.org/10.1007/BF01667080)
- [Public paper PDF](https://cseweb.ucsd.edu/classes/wi09/cse223a/srikanthTouegNew.pdf)
- [John et al., FMCAD 2013](https://doi.org/10.1109/FMCAD.2013.6679411)
- [Source audit](../../../curation/sources/bcastbyz-srikanth-toueg-1987/SOURCE-AUDIT.md)
- [Paper analysis](../../../curation/sources/bcastbyz-srikanth-toueg-1987/PAPER-ANALYSIS.md)
