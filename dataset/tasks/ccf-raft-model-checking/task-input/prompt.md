# Natural-language formalization task

## Model

Model a finite `Servers` set running term-based replicated consensus with
pre-voting, signed commit points, dynamic configurations, joining, retirement,
and check-quorum abdication. Server roles and membership states are supplied
as distinct constants. A log entry is normal data, a signature, or a
reconfiguration, or a retired-node marker.

`Servers` is a finite nonempty set. `NodeOne`, `NodeTwo`, and `NodeThree` are
distinct symbolic server identifiers used by the finite-checker wrapper.
The checker accepts these named configuration-sequence aliases:
`1C1N` is one singleton configuration; `1C2N` is one configuration containing
the first two nodes; `1C3N` is one configuration containing all three;
`2C2N` is the two singleton configurations in order; `2C3N` changes from the
first two nodes to the last two; and `3C2N` changes from the first singleton
to both of the first two nodes and then to the second singleton. `Servers` is
the union of the selected sequence. The environment also supplies natural
`TermCount` and `RequestCount` bounds. Do not hard-code any particular
checker alias or finite bound.

The four network-guarantee constants are distinct model values:
`OrderedNoDup`, `Ordered`, `ReorderedNoDup`, and `Reordered`; `Guarantee` is
one of them. The leadership values `Follower`, `PreVoteCandidate`,
`Candidate`, `Leader`, and `None` are pairwise distinct. The membership
values `Active`, `RetirementOrdered`, `RetirementSigned`,
`RetirementCompleted`, and `RetiredCommitted` are pairwise distinct. The five
message-type values, four log-content-type values, and three pre-vote values
are likewise pairwise distinct within their families. `Nil` is a sentinel
outside `Servers`. `StartTerm` is the natural value two.

## State

`messages` is the integrity-preserving network state. Its representation and
duplication behavior are selected by `Guarantee` as described below.
Per server maintain `configurations`, `hasJoined`, `retirementCompleted`,
`preVoteStatus`, `currentTerm`, `leadershipState`, `membershipState`,
`votedFor`, `isNewFollower`, `log`, `commitIndex`, `votesGranted`,
`sentIndex`, and `matchIndex`. Initial log/configuration state is generated
from the selected configuration sequence as described below.

Initially, the selected configuration sequence determines `Servers` as its
union and its first configuration determines the established nodes. One
established node is chosen as leader; the other established nodes are
followers, and nodes appearing only in later configurations have leadership
state `None`. Established nodes start at term `StartTerm`, while later joiners
start at term zero. All nodes are active, initially vote for `Nil`, are marked
as new followers, and have empty vote sets, empty completed-retirement sets,
and zero match indices.

If the first configuration is a singleton, its initial log is a
reconfiguration entry for that singleton followed by a signature. Otherwise,
the initial log contains a singleton reconfiguration for the chosen leader and
signature, followed by a reconfiguration for the whole first configuration
and another signature. Every established node receives that log, commits its
entire length, marks itself joined, and records the first configuration at the
reconfiguration entry immediately before the final signature. Later joiners
have an empty log and configuration history, commit index zero, and are not
joined. The initial leader's sent index for every server is the initial log
length; every other sent index is zero. The network starts empty in the
representation chosen by `Guarantee`.

For each server, `preVoteStatus` initially is one of the three allowed sets
listed below. The checker excludes an initial state that mixes a server with
only `PreVoteDisabled` and another server whose set contains
`PreVoteEnabled`; it otherwise leaves these choices nondeterministic.

The observable state has these exact source-level domains:

- `preVoteStatus` maps each server to exactly one of the sets containing only
  `PreVoteDisabled`, only `PreVoteCapable`, or both `PreVoteCapable` and
  `PreVoteEnabled`;
- `configurations[i]` is a finite function from log indices to subsets of
  `Servers`; `hasJoined` maps servers to Booleans; and
  `retirementCompleted[i]` is a subset of `Servers`;
- `currentTerm` and `commitIndex` map servers to naturals;
  `leadershipState` and `membershipState` map servers to their respective
  model-value families; `votedFor` maps each server to a server or `Nil`;
  and `isNewFollower` maps servers to Booleans;
- `log[i]` is a finite sequence of log-entry records; `votesGranted[i]` is a
  subset of `Servers`; and `sentIndex[i]` and `matchIndex[i]` are
  server-to-natural functions;
- `messages` has the representation selected by `Guarantee`: per-destination
  sequences for ordered guarantees, a set for reordered/no-duplicate, or a
  record-to-positive-count bag for reordered/duplicate.

## Communication

Vote, pre-vote, and append request/response records carry source,
destination, term, and log metadata. Append requests carry bounded batches.
Messages are removed when handled. Every network mode preserves message
integrity. The two no-duplicate modes suppress duplicate records; the other
two modes retain duplicates. `Next` has no arbitrary channel-loss action:
receive-side actions explicitly discard stale, irrelevant, or handled
records.

Every log entry has natural nonzero `term` and a `contentType`. A normal entry
or signature has exactly those fields; a reconfiguration entry additionally
has `configuration`, a subset of `Servers`; and a retired entry additionally
has `retired`, a subset of `Servers`.

Every message has `source` and `dest` in `Servers` with distinct endpoints,
a natural nonzero `term`, and a `type`. Append-entry requests additionally
have natural `prevLogIndex`, natural `prevLogTerm`, natural `commitIndex`, and
`entries`, a finite sequence of log entries. Append-entry responses add
Boolean `success` and natural `lastLogIndex`. Vote requests add natural
`lastCommittableTerm` and `lastCommittableIndex`. Vote responses add Boolean
`voteGranted` and Boolean `isPreVote`. Propose-vote requests have no
additional field beyond the common message fields.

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

Messages cannot be forged. Depending on `Guarantee`, equal records may be
duplicated, but the protocol does not include an arbitrary network-loss step;
its receive-side drop actions remove stale or irrelevant records. Nodes may
join once and may retire through the modeled phases. This module does not
model Byzantine servers.

## Fairness

`Spec` uses the source `Fairness` predicate over server/network actions in
addition to the stuttering closure of `Next`.

`Fairness` applies weak fairness to each ordered pair's seven receive
actions, to every ordered pair's `AppendEntries` and `RequestVote`, and to
each server's `SignCommittableMessages`, `AdvanceCommitIndex`,
`AppendRetiredCommitted`, `BecomeLeader`, `Timeout`, and
`ChangeConfiguration`. It applies strong fairness to
`BecomeCandidateFromPreVoteCandidate` for each server.

## Properties

Require `TypeInv`, committed `LogInv`, `ElectionSafetyInv`, `LogMatchingInv`,
`LeaderCompletenessInv`, `SignatureInv`, configuration/membership consistency,
retirement safety, monotonic committed logs and terms, and
`RefinementToAbsProp` to the abstract append/copy consensus behavior.

The required property operators have these pinned-source meanings:

- `TypeInv` is the conjunction of all state and message domains stated above.
- `LogInv` makes every pair of committed logs prefix-comparable.
  `MoreThanOneLeaderInv` permits at most one leader in a given term.
  `CandidateTermNotInLogInv` says that a candidate already supported by a
  quorum has no entry of its candidate term in any server log.
- `ElectionSafetyInv` preserves the pinned source's fold: for every leader,
  the maximum term contributed by entries equal to that leader's current
  term is no smaller than the corresponding fold over any peer's log.
  `LogMatchingInv` says equal terms at an equal index imply equal prefixes
  through that index. `QuorumLogInv`
  requires every quorum of a server's current configuration to contain a
  copy of that server's committed prefix.
- `LeaderCompletenessInv` requires a leader in a higher term to contain each
  peer's committed prefix. `SignatureInv` requires every positive commit
  index to select a signature entry. `MonoTermInv` prevents a sender's
  current term from falling below a term on one of its messages.
  `MonoLogInv` makes log terms nondecreasing and permits a strict term rise
  only immediately after a signature.
- `NoLeaderBeforeInitialTerm` forbids leaders below `StartTerm`.
  `LogConfigurationConsistentInv` ties every active configuration to its
  reconfiguration entry and commit status.
  `MembershipStateConsistentInv` ties each retirement phase to the retirement
  entry's signed, committed, and globally-known status.
  `CommitCommittableIndices` permits zero commitment only with no signature
  index and otherwise requires commitment at a signature index.
- `ReplicationInv` requires the largest committed prefix to be present on a
  quorum of a committed configuration. `RetiredCommittedInv` permits a
  retired-content entry only after the referenced nodes' retirement entries
  are committed. `RetirementCompletedNotInConfigsInv` excludes every
  completed-retirement node from all active configurations, and
  `RetirementCompletedAreRetirementCompletedInv` requires each such record to
  agree with the membership state derived from the local committed log.
  `MatchIndexBoundedByLogInv` bounds a same-term follower's acknowledged
  match index by its log length.
- `CommittedLogAppendOnlyProp` makes each committed log append-only over
  time. `MonotonicTermProp` makes every current term nondecreasing.
  `MonotonicMatchIndexProp` makes match indices nondecreasing except on a
  leader-election step. `PermittedLogChangesProp` limits log changes to
  pending/follower installation, leader extension, or a newly elected
  leader's truncation to its committable prefix.
- `StateTransitionsProp` restricts leadership-state edges according to each
  server's pre-vote capability. `MembershipStateTransitionsProp` makes
  `RetiredCommitted` terminal. `PendingBecomesFollowerProp` requires a
  `None` node that newly appears in its known server set to become a
  follower. `NeverCommitEntryPrevTermsProp` requires a leader that advances
  commitment to commit an entry from its current term.
- `RefinementToAbsProp` projects each server to the term sequence of its
  committed log and requires the abstract append-or-copy-max-and-extend
  consensus behavior.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Active`, `AppendEntriesRequest`, `AppendEntriesResponse`, `Candidate`, `Follower`, `Guarantee`, `Leader`, `NodeOne`, `NodeThree`, `NodeTwo`, `None`, `Ordered`, `OrderedNoDup`, `PreVoteCandidate`, `PreVoteCapable`, `PreVoteDisabled`, `PreVoteEnabled`, `ProposeVoteRequest`, `Reordered`, `ReorderedNoDup`, `RequestVoteRequest`, `RequestVoteResponse`, `RetiredCommitted`, `RetirementCompleted`, `RetirementOrdered`, `RetirementSigned`, `Servers`, `TypeEntry`, `TypeReconfiguration`, `TypeRetired`, `TypeSignature`
- Variables: `commitIndex`, `configurations`, `currentTerm`, `hasJoined`, `isNewFollower`, `leadershipState`, `log`, `matchIndex`, `membershipState`, `messages`, `preVoteStatus`, `retirementCompleted`, `sentIndex`, `votedFor`, `votesGranted`
- Actions: `ABSCopyMaxAndExtend(i)`, `AcceptAppendEntriesRequest(i, j, logOk, m)`, `AdvanceCommitIndex(i)`, `AppendEntries(i, j)`, `AppendEntriesAlreadyDone(i, j, index, m)`, `AppendEntriesRequestTypeOK(m)`, `AppendEntriesResponseTypeOK(m)`, `AppendRetiredCommitted(i)`, `BecomeCandidate(i)`, `BecomeCandidateFromPreVoteCandidate(i)`, `BecomeLeader(i)`, `BecomePreVoteCandidate(i)`, `CandidateVarsTypeInv`, `ConflictAppendEntriesRequest(i, index, m)`, `CoverageExpressions`, `DropIgnoredMessage(i, j, m)`, `DropStaleResponse(i, j, m)`, `EntryTypeOK(entry)`, `Fairness`, `HandleAppendEntriesResponse(i, j, m)`, `HandleRequestVoteResponse(i, j, m)`, `InitCandidateVars`, `InitLeaderVars`, `InitLogConfigServerVars(startNodes, logPrefix(_,_))`, `InitMessagesVars`, `InitPreVoteStatus`, `InitReconfigurationVars`, `IsRetiredCommitted(i)`, `IsRetiredCommittedLog(log_i, commit_index_i, i)`, `LeaderVarsTypeInv`, `LogVarsTypeInv`, `MCInitPreVoteStatus`, `MessageVarsTypeInv`, `NoConflictAppendEntriesRequest(i, j, m)`, `ProposeVoteRequestTypeOK(m)`, `RcvAppendEntriesRequest(i, j)`, `RcvAppendEntriesResponse(i, j)`, `RcvDropIgnoredMessage(i, j)`, `RcvRequestVoteRequest(i, j)`, `RcvRequestVoteResponse(i, j)`, `RcvUpdateTerm(i, j)`, `Receive(i, j)`, `ReconfigurationVarsTypeInv`, `RejectAppendEntriesRequest(i, j, m, logOk)`, `RequestVote(i, j)`, `RequestVoteRequestTypeOK(m)`, `RequestVoteResponseTypeOK(m)`, `ReturnToFollowerState(i, m)`, `ServerVarsTypeInv`, `SigTermProposeVote(i)`, `UpdateTerm(i, j, m)`
- Operators: `CandidateTermNotInLogInv`, `ChangeConfigurationInt(i, newConfiguration)`, `CheckQuorum(i)`, `ClientRequest(i)`, `CommitCommittableIndices`, `CommittedLogAppendOnlyProp`, `ElectionSafetyInv`, `Init`, `LeaderCompletenessInv`, `LogConfigurationConsistentInv`, `LogInv`, `LogMatchingInv`, `MCChangeConfigurationInt(i, newConfiguration)`, `MCCheckQuorum(i)`, `MCClientRequest(i)`, `MCInit`, `MCRcvProposeVoteRequest(i, j)`, `MCSend(msg)`, `MCSignCommittableMessages(i)`, `MCTimeout(i)`, `MatchIndexBoundedByLogInv`, `MembershipStateConsistentInv`, `MembershipStateTransitionsProp`, `MonoLogInv`, `MonoTermInv`, `MonotonicMatchIndexProp`, `MonotonicTermProp`, `MoreThanOneLeaderInv`, `NeverCommitEntryPrevTermsProp`, `Next`, `Nil`, `NoLeaderBeforeInitialTerm`, `PendingBecomesFollowerProp`, `PermittedLogChangesProp`, `QuorumLogInv`, `RcvProposeVoteRequest(i, j)`, `RefinementToAbsProp`, `ReplicationInv`, `RetiredCommittedInv`, `RetirementCompletedAreRetirementCompletedInv`, `RetirementCompletedNotInConfigsInv`, `Send(m)`, `SignCommittableMessages(i)`, `SignatureInv`, `Spec`, `StateTransitionsProp`, `Timeout(i)`, `TypeInv`

## Deliverables

Write executable `Solution.tla` in direct TLA+. Keep signature
commit boundaries, multi-configuration quorum checks, and retirement phases
observable.
