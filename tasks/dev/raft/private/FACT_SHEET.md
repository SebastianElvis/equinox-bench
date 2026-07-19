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
