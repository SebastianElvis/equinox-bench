# Fast Paxos protocol fact sheet

- Why selected: the paper's collision-recovery rule makes this a compact test
  of relational quorum reasoning; ordinary-majority or ordinary-Paxos
  reconstructions remain executable but are behaviorally wrong.
- Participants: clients, acceptors, one abstract recovery coordinator, learner.
- State: submitted values, opened fast ballots, promises, persistent votes,
  classic requests, and learned values.
- Communication: unordered persistent message sets; delay/loss by stuttering.
- Fast path: direct acceptor votes; a same-value fast quorum chooses.
- Collision: distinct values may be voted in the same fast ballot.
- Recovery: a higher classic ballot collects a classic quorum and preserves
  every value that might already satisfy a hidden fast quorum.
- Safety: one chosen value across every fast and classic ballot.
- Liveness: a chosen value is eventually learned under declared weak fairness.
- Fault boundary: crash-stop/pause is allowed for safety; progress selects a
  nonfaulty weakly fair path.
- Exact public types: `Ballot`, `ClassicBallot`, `VoteRecord`,
  `PromiseRecord`, and `ClassicRequestRecord` are exposed aliases; all eight
  observable variables are typed only through these aliases and supplied
  constant sets.
- Primary reference: Leslie Lamport,
  [*Fast Paxos*](https://doi.org/10.1007/s00446-006-0005-x), *Distributed
  Computing* 19(2), 79–103 (2006).
- Artifact reference: pinned official TLA+ Examples
  [`SimplifiedFastPaxos/FastPaxos.tla`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SimplifiedFastPaxos/FastPaxos.tla).
