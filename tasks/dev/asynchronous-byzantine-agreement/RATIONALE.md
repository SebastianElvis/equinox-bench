# Single-candidate Bracha–Toueg Byzantine broadcast projection

## Summary

This task exposes one candidate's authenticated ECHO/READY behavior from
Bracha and Toueg's asynchronous Byzantine Agreement broadcast. It
operationalizes the official TLA+ Examples counter abstraction as a finite
identity-level model.

## Why selected

The task combines three nearby thresholds, two message phases, Byzantine
equivocation, distinct-sender authentication, a correct-versus-faulty
transmitter boundary, and conditional temporal progress. Plausible executable
specifications can pass type checking while using the wrong rounded majority,
letting Byzantine identities forge messages, skipping the READY amplification
rule, or claiming faulty-transmitter termination.

## Source boundary

The upstream artifact is named `aba-asyn-byz`, but it tracks only whether one
candidate value is accepted. It does not model two simultaneous values,
randomized scheduler choices, or the multi-round probabilistic consensus
protocol from the earlier sections of the paper. The benchmark therefore
states and scores only the one-value Figure 3 projection: unforgeability,
correct-transmitter validity, and relay. Agreement between competing values,
the quorum-intersection argument that prevents conflicting READY messages, and
cross-value exclusivity of correct ECHO/READY sends are not represented or
evaluated.

## Key semantic discriminators

- The echo threshold is the least integer strictly greater than half of
  `N+T`; it is not an ordinary majority or an `N-T` quorum.
- A correct process may amplify ECHO or READY from READY evidence, but READY
  remains a later local stage: it cannot be sent before that process's ECHO.
- Correct identities are authenticated; Byzantine traffic is selective but
  cannot be attributed to a correct sender.
- The transmitter and Byzantine traffic are not fair. Correct local actions
  and correct-to-correct deliveries are weakly fair per action instance. This
  deterministic benchmark assumption is stronger than the artifact's
  aggregate weak fairness and differs from the paper's probabilistic fair
  scheduler.
- Correct-transmitter validity and post-decision relay are distinct temporal
  obligations. Faulty-transmitter unconditional termination is intentionally
  absent.

## Provenance

The prompt and identity-level oracle are newly authored from the pinned,
MIT-licensed official artifact and the primary paper. No TLA+ fragments appear
in the natural-language prompt.

## References

- [Pinned official artifact](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/aba-asyn-byz)
- [Pinned TLA+ module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/aba-asyn-byz/aba_asyn_byz.tla)
- [TLA+ Examples MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md)
- [Bracha and Toueg, JACM 1985](https://doi.org/10.1145/4221.214134)
- [Public paper PDF](https://users.dimi.uniud.it/~gabriele.puppis/teaching/Distributed%20Systems/Additional%20material/Reading%20notes/Bracha-Toueg%20asyncronous%201-crash%20consensus.pdf)
- [Source audit](../../../curation/sources/asynchronous-byzantine-agreement/SOURCE-AUDIT.md)
- [Paper analysis](../../../curation/sources/asynchronous-byzantine-agreement/PAPER-ANALYSIS.md)
