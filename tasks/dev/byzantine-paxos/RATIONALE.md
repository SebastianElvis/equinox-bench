# Byzantine Paxos: task rationale

## Summary

This task asks an agent to formalize the safety core of BPCon, Leslie
Lamport’s Byzantine refinement of single-decree Paxos. Good acceptors emulate
ordinary Paxos while malicious leaders equivocate and malicious acceptors
fabricate authenticated messages. A two-level certificate—Byzantine quorum
plus weak-quorum relay evidence—prevents conflicting decisions.

## Why selected

It is a compact but expert-level NL-to-TLA+ challenge. A model that merely
knows textbook Paxos will usually omit `knowsSent`, accept a leader proposal
without a proof, use an ordinary quorum intersection, or incorrectly prevent
Byzantine equivocation. Those errors often pass shallow “TLC runs” checks but
are separated by bounded traces and targeted mutants.

The lineage is especially valuable because the source has a machine-checked
refinement proof, making its unusual knowledge predicate auditable.

## Key semantic discriminators

- Byzantine quorums must intersect at a good acceptor, not merely at a
  Byzantine identity.
- Good relays require locally known, actually sent phase-1b evidence.
- Carry-over combines a Byzantine quorum with a separate weak quorum.
- Leaders and faulty acceptors may equivocate, but authenticated good
  identities cannot be forged.
- A good vote requires a matching Byzantine quorum of relay messages.

## Provenance

The prompt and finite oracle are newly authored from the pinned MIT-licensed
BPCon artifact. The source paper is author-hosted and has no open license
asserted here; see the rights notes under `docs/related-work`.

## References

- [Lamport, “Byzantizing Paxos by Refinement,” DISC
  2011](https://doi.org/10.1007/978-3-642-24100-0_22)
- [BPCon project page and formal
  artifacts](https://lamport.azurewebsites.net/tla/byzpaxos.html)
- [Pinned artifact directory in TLA+
  Examples](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos)
- [Castro and Liskov, “Practical Byzantine Fault Tolerance,” OSDI
  1999](https://www.usenix.org/conference/osdi-99/presentation/practical-byzantine-fault-tolerance)

## Evaluation value

The task probes fault-model fidelity, authenticated identities, epistemic
state, quorum algebra, value carry-over, ballot monotonicity, persistent
messages, and historical agreement. It is safety-only because the audited
artifact intentionally leaves leader assumptions for liveness unspecified.
