# Fast Paxos source audit

## Sources and rights

The semantic authority is Lamport's *Fast Paxos*, especially the coordinator
selection rule in Section 3.2 and the quorum requirements in Section 4. The
author-hosted Microsoft Research PDF has SHA-256
`d7d0d6f8c8d7a328e055350b569e853dcb1ee057f4ce271895bd6fac92ffea46`.
It has no asserted open-content license and is private-only pending
redistribution review.

The artifact-backed starting point is the official TLA+ Examples repository
at revision `47b0e2cc0268836b89f5ce451f38e5df5f1cf773`. Its simplified
`FastPaxos.tla` has SHA-256
`a02b8b22a53640ad5184b0c6cc7484f2aeb5ce5f91c1b05c4753bf4909446687`
and is covered by the repository MIT license (archived license SHA-256
`9fce60dd2b6c2be72803e96fc67f0a34b91b073ead999cea21d00c33b8bce147`).

## Source-to-oracle decisions

The Examples artifact assumes one coordinator and uses a simplified
majority-of-fast-quorum collision rule. The benchmark instead implements the
paper's general rule: after a classic quorum reports its highest prior ballot
`h`, a fast-round value remains possible when there is a fast quorum whose
reported intersection all voted for that value at `h`.

The finite oracle uses persistent vote and message sets. Lost or delayed
delivery is represented by an enabled receive action that may stutter
indefinitely when fairness is absent. Crash/restart with stable storage is
therefore observationally equivalent to pausing.

Ballot zero is the single initial fast ballot; every higher bounded ballot is
classic recovery. This prevents an unsound later direct fast round without
the coordinator phase that the full protocol would require. Fast decisions
use fast quorums, classic decisions use classic quorums, and votes never mix
across ballots.

## Known scope limits

- one consensus decree, no replicated log;
- no Byzantine identities or forged messages;
- no reconfiguration;
- no optional uncoordinated recovery;
- nondeterministic choice, not probability; and
- weak fairness is a progress boundary, not a failure-detector model.

## Audit status

Status: `machine_audited_pending_independent_expert_review`.
