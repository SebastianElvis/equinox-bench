# Fast Paxos protocol fact sheet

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
