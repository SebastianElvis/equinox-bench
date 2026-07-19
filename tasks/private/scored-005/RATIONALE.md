# Parity-guided Byzantine binary agreement

## Summary

This task composes an asynchronous binary-value broadcast with a round-local
auxiliary-set exchange and a parity-guided decision loop. Correct participants
count distinct channel-identified, non-forgeable sender identities, while
Byzantine participants may equivocate separately to different recipients.

## Why selected

The protocol combines several mistakes that remain invisible to a simple
agreement invariant: off-by-one Byzantine thresholds, duplicate-sender
counting, accidental suppression of equivocation, cross-round message reuse,
qualifiers not contained in locally delivered values, mutable decisions, and
generic fairness substituted for the source's parity-good broadcast
condition. It also has independently published formal evidence for both its
inner and outer components.

## Key semantic discriminators

- rebroadcast requires `t+1` distinct identities and delivery requires
  `2t+1`;
- Byzantine identities may support both bits and may send different auxiliary
  sets to different recipients, but cannot forge correct identities;
- all broadcast and auxiliary evidence is round-tagged;
- a round advances using `n-t` distinct nonempty auxiliary senders whose union
  is contained in the receiver's contestant set;
- singleton qualifiers decide only when equal to the current round parity;
- two-bit qualifiers select the current parity as the next estimate;
- the first decision is immutable; and
- agreement and validity are unconditional, while termination is conditional
  on observing a parity-good broadcast round.

## Provenance

This is a paper-derived task. The prompt and oracle are newly authored from
the cited CC BY 4.0 paper; no executable author artifact is claimed or used as
the oracle. They
use an explicit bounded identity-level model rather than copying the paper's
threshold-automaton notation. Protocol, message, and action names are
neutralized in the scored prompt.

The finite oracle stores at most one Byzantine auxiliary payload for each
sender, recipient, and round. This preserves the observable behavior needed by
the outer loop because a receiver only uses each sender once and observes the
union of the selected payloads; arbitrary Byzantine equivocation remains
available independently at different recipients. The bounded
`UniformDelivery` obligation is also intentionally discharged when a receiver
has advanced beyond the observed round or entered the terminal cutoff. It is a
finite outer-loop projection, not the paper's full unbounded BV-Uniformity and
BV-Termination contract.

## References

- [DISC 2022 paper](https://doi.org/10.4230/LIPIcs.DISC.2022.10)
- [arXiv record](https://arxiv.org/abs/2206.04489)
- [Paper analysis and finite-model boundary](../../../curation/sources/redbelly-disc-2022/PAPER-ANALYSIS.md)

## Review status

Source identity, rights, thresholds, safety properties, and the fairness
boundary and independent source/model review are audited. The executable
oracle and 48-trace corpus are machine-audited. All 14 retained mutants have
machine-generated distinguishing evidence: 13 exact projected traces and one
TLC temporal counterexample. Lexical leakage review, blind reconstruction,
adjudication, and release signoff remain pending.
