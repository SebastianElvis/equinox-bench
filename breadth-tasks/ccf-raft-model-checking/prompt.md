# Natural-language formalization task

## Model

Model a finite `Servers` set running term-based replicated consensus with
pre-voting, signed commit points, dynamic configurations, joining, retirement,
and check-quorum abdication. Server roles and membership states are supplied
as distinct constants. A log entry is normal data, a signature, or a
reconfiguration.

## State

`messages` is the integrity-preserving ordered/no-duplicate network state.
Per server maintain `configurations`, `hasJoined`, `retirementCompleted`,
`preVoteStatus`, `currentTerm`, `leadershipState`, `membershipState`,
`votedFor`, `isNewFollower`, `log`, `commitIndex`, `votesGranted`,
`sentIndex`, and `matchIndex`. Initial log/configuration state is generated
from the supplied initial network and log-prefix constants.

## Communication

Vote, pre-vote, and append request/response records carry source,
destination, term, and log metadata. Append requests carry bounded batches.
Messages are removed when handled; the configured network preserves message
integrity and uniqueness while permitting explicit server message drops.

## Transitions

A timeout may enter pre-vote or candidacy. Pre-votes do not increment the
term until sufficient evidence permits candidacy. Vote grants enforce
membership, term, and up-to-date log conditions. A quorum of votes elects a
leader, which initializes optimistic `sentIndex` and acknowledged
`matchIndex`.

Leaders append client data, periodic signature entries, reconfiguration
entries, and retirement-completed records. Only signature-delimited prefixes
are committable. Advancing commitment requires quorum agreement in every
configuration relevant to that index, including both old and new
configurations. Append handling rejects inconsistent prefixes, performs at
most one follower rollback per term via `isNewFollower`, installs entries,
and rolls back derived configurations consistently. Check-quorum may make a
leader abdicate. Receive actions update newer terms before reprocessing the
same message and discard stale or irrelevant records.

## Faults

Messages to a server may be dropped, but not forged or duplicated. Nodes may
join once and may retire through the modeled phases. This artifact does not
model Byzantine servers.

## Fairness

`Spec` uses the source `Fairness` predicate over server/network actions in
addition to the stuttering closure of `Next`.

## Properties

Require `TypeInv`, committed `LogInv`, `ElectionSafetyInv`, `LogMatchingInv`,
`LeaderCompletenessInv`, `SignatureInv`, configuration/membership consistency,
retirement safety, monotonic committed logs and terms, and
`RefinementToAbsProp` to the abstract append/copy consensus behavior.

## Observable Interface

Expose the source constants and all variables listed in State. Required
actions/operators are `Init`, `BecomePreVoteCandidate(i)`,
`BecomeCandidate(i)`, `BecomeCandidateFromPreVoteCandidate(i)`, `Timeout(i)`,
`RequestVote(i,j)`, `AppendEntries(i,j)`, `BecomeLeader(i)`,
`ClientRequest(i)`, `SignCommittableMessages(i)`,
`ChangeConfigurationInt(i,newConfiguration)`, `ChangeConfiguration(i)`,
`AppendRetiredCommitted(i)`, `AdvanceCommitIndex(i)`, `CheckQuorum(i)`,
all `Handle*`, `Rcv*`, term-update and stale-message actions, `Receive(i,j)`,
`NextInt(i)`, `Next`, `Fairness`, `Spec`, `TypeInv`, and every property named
in Properties.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Keep signature
commit boundaries, multi-configuration quorum checks, and retirement phases
observable.

## Provenance

Grounded in Microsoft's pinned
[CCF consensus specification](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consensus/ccfraft.tla)
and [finite checker](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consensus/MCccfraft.tla).
