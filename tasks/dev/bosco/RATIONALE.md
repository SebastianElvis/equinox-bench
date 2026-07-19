# Bosco consensus front end

## Summary

This task asks an agent to formalize Bosco's authenticated VOTE collection,
one-step decision, and fallback-estimate handoff under Byzantine equivocation.

## Why selected

Bosco combines two close strict thresholds with a distinct-sender response
threshold, fast-path priority, authenticated equivocation, and two conditional
one-step resilience bounds. A model can parse and execute while subtly using
ordinary majority, counting duplicate Byzantine records as two responders,
letting fallback override a safe fast-path value, or claiming impossible
deterministic asynchronous termination.

## Key semantic discriminators

- Vote records and distinct responding identities are counted differently.
- The high threshold has priority over the fallback rule.
- Exactly one low-threshold value replaces the local estimate; zero or two
  qualifying values retain the process's proposal.
- Byzantine senders may equivocate but cannot forge a correct sender.
- Front-end progress uses per-instance correct-message fairness; the abstract
  underlying consensus has no modeled transition or decision.
- Strong and weak one-step behavior require, respectively, more than seven and
  more than five times the fault bound.

## Source boundary and ambiguity

The official artifact models only the first Bosco stage and checks the
paper's early-agreement and estimate-compatibility lemmas. It neither invokes
nor specifies the underlying consensus protocol. Its fallback actions cover a
unique low-threshold value and the case where both values qualify, but omit the
even-parity case where neither value strictly exceeds the low threshold. The
paper's pseudocode retains the current estimate whenever there is not exactly
one qualifying value, so the benchmark includes that missing parity case and
records the divergence in the source audit.

RS-Bosco and its random local coin are out of scope. No probability claim is
scored.

## Provenance

The prompt and identity-level oracle are newly authored from the pinned,
MIT-licensed TLA+ Examples artifact and the primary DISC paper. The prompt
contains only the small TLA+ representation contract required to make the
observable API unambiguous: the exact vote-record fields, function domains,
and quoted phase literals. It contains no source pseudocode or transition
formula copied from the artifact. The public task retains the protocol name
because it is a development task.

## References

- [Pinned official artifact](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bosco)
- [Pinned TLA+ module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bosco/bosco.tla)
- [TLA+ Examples MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md)
- [Song and van Renesse, DISC 2008](https://doi.org/10.1007/978-3-540-87779-0_30)
- [Cornell author PDF](https://research.cs.cornell.edu/Quicksilver/public_pdfs/52180438.pdf)
- [DBLP record](https://dblp.org/rec/conf/wdag/SongR08)
- [Source audit](../../../curation/sources/bosco/SOURCE-AUDIT.md)
- [Paper analysis](../../../curation/sources/bosco/PAPER-ANALYSIS.md)
