# Recoverable atomic commit with backup coordination

## Summary

Participants persist yes/no votes and transaction states while a primary or
backup coordinator collects recovery evidence, records a decision, and sends
durable per-participant announcements across bounded crashes and leader epochs.

## Why selected

Atomic commit is central to distributed storage, and the recovery variant
forces a specification to distinguish persistent from volatile state. The
backup cannot simply abort an uncertain transaction: it must reconstruct a
safe certificate and preserve any decision already exposed to a participant.

## Key semantic discriminators

Yes votes imply prepared state; no votes imply abort; promotion resets only
volatile collection state; decision records and participant state survive
crashes; commit needs all-yes or committed evidence; abort needs a complete
certificate with a no vote and no committed evidence; stale collection state
cannot cross epochs; and all nonempty coordinator decisions must agree.

## Provenance

This is a semantic recovery variant of the MIT-licensed TwoPhase and
2PCwithBTM specifications in the official TLA+ Examples corpus, rooted in the
Gray–Lamport transaction-commit lineage. The epoch fencing, bounded crash
model, prompt, oracle, traces, and mutants are new benchmark curation.
