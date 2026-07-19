# Evidence-based completion with a standby coordinator

## Summary

A primary coordinator resolves a one-shot operation after workers certify or
cancel. The primary may then obscure its decision. A standby coordinator must
reconstruct a safe decision from worker states, including partially applied
decisions, while at most one worker may become unavailable.

## Why selected

This compact protocol exposes a difficult distributed-systems distinction:
absence of a visible coordinator decision is not evidence that no decision was
made. It tests whether an agent can formalize decision reconstruction,
one-sided evidence, partial dissemination, failures, and weak fairness without
being distracted by a large message vocabulary.

## Key semantic discriminators

Finalization requires every worker certified or at least one worker already
finalized. Cancellation requires cancelled or unavailable evidence and is
forbidden after any finalization. Only the primary may decide while the
decision is open; only the standby may decide while it is obscured. At most
one worker becomes unavailable. Worker decisions are terminal, and fairness
must cover worker progress plus both coordinator roles.

## Provenance

The task is an anonymized behavioral reconstruction of the MIT-licensed
`2PCwithBTM` PlusCal/TLA+ artifact in the official TLA+ Examples corpus. The
structured prompt, observable API, finite configurations, hidden properties,
trace basis, and mutation suite are newly curated benchmark material.

## References

- [Official TLA+ 2PC with backup transaction-manager artifact](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/transaction_commit)
- [Pinned `2PCwithBTM.tla` source](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/transaction_commit/2PCwithBTM.tla)

## Review status

The exact public contract, pinned artifact relationship, finite oracle,
40-trace corpus, candidate-property counterfactuals, and four fairness/lasso
cases are machine-audited. Direct TLA+ and independently authored PlusCal
goldens pass the same evaluator gates. All 12 retained mutants have
machine-generated distinguishing evidence. Independent finite-oracle review,
blind reconstruction, lexical leakage review, adjudication, and release
signoff remain pending.
