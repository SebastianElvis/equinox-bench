# Raft fact sheet

- Fault model: crash/recovery; non-Byzantine server identities.
- Durable state: current term, vote in current term, and log.
- Volatile state: role, commit knowledge, and applied prefix.
- Transport: persistent unordered message records; delay, loss, duplicates,
  and old-term reordering are allowed.
- Election: one intersecting quorum; candidates must be at least as
  up-to-date as voters.
- Replication: previous-index/previous-term prefix check, conflicting suffix
  truncation, idempotent identical entry.
- Commitment: quorum acknowledgement in the leader's current term, with older
  entries committed only as part of the witnessed prefix.
- Checked safety: election safety, log matching, leader completeness,
  committed-value uniqueness, and applied-prefix safety.
- Progress: weak fairness on an explicitly stable non-crashing path; no
  probabilistic timeout claim.
- Observable contract: nine exact public type aliases, fifteen observable
  variables, eleven parameterized actions, and candidate-authored `Safety`
  and `Liveness` diagnostics.
- Selection rationale: the task combines elections, quorum reasoning,
  replicated-log repair, durable-versus-volatile crash state, unordered old
  messages, current-term commitment, and conditional liveness in one bounded
  model. These interactions distinguish behavioral formalization from a
  syntactically valid Raft sketch.
- Primary reference:
  [USENIX ATC 2014 paper page](https://www.usenix.org/conference/atc14/technical-sessions/presentation/ongaro).
- Formal artifact:
  [pinned CC BY 4.0 `raft.tla`](https://github.com/ongardie/raft.tla/blob/6ecbdbcf1bcde2910367cdfd67f31b0bae447ddd/raft.tla).
