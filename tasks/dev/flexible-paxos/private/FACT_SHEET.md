# Protocol fact sheet

- Domain: crash-fault consensus, one decree.
- Participants: clients, coordinators, acceptors, learner.
- Communication: persistent unordered records abstract delay, loss, and
  duplicate delivery.
- Authentication: non-Byzantine role identities.
- Phase-one rule: all promises come from one member of `Phase1Quorum`.
- Phase-two rule: a decision uses one member of `Phase2Quorum` in one ballot.
- Only quorum axiom: every phase-one quorum intersects every phase-two quorum.
- Recovery: carry the value at the maximum previously accepted ballot reported
  by the selected phase-one quorum; choose a submitted value only if all report
  no prior vote.
- Fencing: promises strictly increase; acceptance permits the current promised
  ballot and rejects lower ballots.
- Safety: agreement, valid learning, safe requests, request/vote
  correspondence, per-ballot uniqueness.
- Progress: weak fairness for declared actions; only already chosen values are
  required eventually to be learned.
- Exclusions: no MultiPaxos slots, leader leases, reconfiguration, Byzantine
  faults, or real time.
