# Raft elections, replicated log, and crash recovery

Write an executable TLA+ or PlusCal specification of the bounded Raft protocol
described below.

## Model

`Server` and `Command` are finite nonempty sets. Terms range from zero through
`MaxTerm`; log positions range from one through `MaxSlot`. `Quorum` is a
nonempty family of subsets of `Server`, and every two supplied quorums
intersect. `Follower`, `Candidate`, and `Leader` are distinct role values.
`None` is not a server.

Use these exact public type aliases and TLA+ set expressions:

- `Term == 0..MaxTerm`;
- `LogEntry == [term : Term, cmd : Command]`;
- `RequestVoteRecord == [cand : Server, term : Term, lastIndex : 0..MaxSlot,
  lastTerm : Term]`;
- `VoteRecord == [voter : Server, cand : Server, term : Term]`;
- `AppendRecord == [leader : Server, follower : Server, term : Term,
  prevIndex : 0..MaxSlot, prevTerm : Term, index : 1..MaxSlot,
  entryTerm : Term, cmd : Command, leaderCommit : 0..MaxSlot]`;
- `AckRecord == [follower : Server, leader : Server, term : Term,
  index : 1..MaxSlot, leaderCommit : 0..MaxSlot, success : BOOLEAN]`;
- `CommittedRecord == [index : 1..MaxSlot, term : Term, cmd : Command]`;
- `ElectionHistoryRecord == [leader : Server, term : Term,
  log : Seq(LogEntry)]`; and
- `CommitHistoryRecord == [leader : Server, term : Term,
  index : 1..MaxSlot, log : Seq(LogEntry)]`.

The required observable variables have these exact types:

- `proposed \in SUBSET Command`, `up \in SUBSET Server`;
- `currentTerm \in [Server -> Term]`;
- `votedFor \in [Server -> (Server \cup {None})]`;
- `role \in [Server -> {Follower, Candidate, Leader}]`;
- `log \in [Server -> Seq(LogEntry)]`;
- `electionReq \in SUBSET RequestVoteRecord`;
- `voteResp \in SUBSET VoteRecord`;
- `appendReq \in SUBSET AppendRecord`;
- `appendResp \in SUBSET AckRecord`;
- `commitIndex \in [Server -> 0..MaxSlot]`;
- `committed \in SUBSET CommittedRecord`;
- `elections \in SUBSET ElectionHistoryRecord`;
- `commitEvents \in SUBSET CommitHistoryRecord`; and
- `applied \in [Server -> Seq(Command)]`.

The exact message and history record fields are therefore:

- vote request: `cand`, `term`, `lastIndex`, `lastTerm`;
- vote response: `voter`, `cand`, `term`;
- append request: `leader`, `follower`, `term`, `prevIndex`, `prevTerm`,
  `index`, `entryTerm`, `cmd`, `leaderCommit`;
- append response: `follower`, `leader`, `term`, `index`, `leaderCommit`,
  `success`;
- committed entry: `index`, `term`, `cmd`;
- election history: `leader`, `term`, `log`;
- commit history: `leader`, `term`, `index`, `log`.

Message sets are persistent. An old vote or append request may be processed
after newer traffic, and messages to different servers have no FIFO order.
Duplicate processing has no new observable effect.

## Persistent and volatile state

Initially every server is running in term zero as a follower, with no vote and
an empty log. All message, history, proposal, commitment, and applied sets or
sequences are empty.

`currentTerm`, `votedFor`, and `log` are durable. A crash removes the server
from `up`, resets its role to follower, and loses its volatile `commitIndex`
and applied sequence. It must not erase or decrease the durable term, vote, or
log. Recovery returns the server as a follower with its durable state intact.

## Elections

`StartElection(n)` is available to a running nonleader below `MaxTerm`. It
increments the durable term, becomes a candidate, votes for itself, records
that vote, and sends a request containing the candidate's last log index and
last log term.

`GrantVote(v,c,t)` processes a recorded request. The voter must be running and
must differ from the candidate because a candidate's self-vote is performed
only by `StartElection`. It must reject terms below its current term and may
vote only if the request is
from a higher term or its durable same-term vote is empty or already for that
candidate. The candidate is up-to-date when its last log term is greater than
the voter's, or the terms are equal and its last index is at least the voter's.
A higher-term request updates the voter's term. Granting records the durable
vote and makes the voter a follower.

`BecomeLeader(c,t)` requires the candidate to be running in its current term
and to hold votes from every member of one supplied quorum. It records a
snapshot of the successful leader's log in `elections`.

## Replication and commitment

`Propose(c)` records a client command once. `AppendLocal(l,c)` lets a running
leader append a not-yet-present submitted command, tagged with its current
term, while the finite log bound has space.

`SendAppend(l,f,i)` records an append request for one entry of a running
leader's log. It includes the immediately preceding index and term, the entry,
and the leader's current commit index. A leader may therefore send different
entries or later commit information in arbitrary order.

`HandleAppend(f,l,t,i)` processes one matching request at a running follower.
A stale term produces a negative response without changing durable state. A
nonstale term makes the receiver a follower and updates its term, clearing its
vote only when the term increases. Success requires the previous index to
exist and its term to match, with index zero as the empty-prefix base case.
On success, an already identical entry is retained; otherwise the conflicting
suffix beginning at the request index is truncated and the requested entry is
appended. The follower advances its commit index only up to both the leader's
commit index and the end of its new log. Each handled request records a
positive or negative response.

`Commit(l,i)` advances a running leader from its current commit index through
`i` only when the entry at `i` is from the leader's current term and one
quorum, counting the leader, has successful current-term acknowledgements
through at least `i`. It adds the entire newly known prefix to `committed` and
records a log snapshot in `commitEvents`. Older-term entries may become
committed as part of that prefix, but an older-term entry alone may not be the
direct commit witness.

`Apply(n)` appends exactly the next command when that position is within the
server's known committed prefix and agrees with the global committed history.

## Safety

`TypeOK` checks all constant assumptions, state types, message schemas, and
finite bounds. `Safety` includes:

- at most one successful leader per term;
- log matching: equal entry terms at the same position imply equal prefixes;
- leader completeness: every later-term successful leader contains each
  earlier committed entry;
- a current-term witness for each commit event and one committed value per
  position; and
- applied commands matching the unique committed prefix.

## Fairness and liveness

Safety must not depend on delivery or availability. `Crash` and `Recover` are
not fair: a server may remain stopped indefinitely.

`Spec` uses weak fairness for the protocol and client actions other than crash
and recovery. This represents the paper's selected stable, nonfaulty progress
path with eventual message handling. It does not model randomized timeout
probabilities and does not claim that arbitrary split-vote executions elect a
leader. `Liveness` requires that whenever a running server knows position `i`
is committed, it eventually applies through `i` or crashes.

## Observable interface and deliverables

Keep every variable, action signature, and required operator named in
`task.yaml`. Auxiliary variables and helper operators are allowed and are
projected away. Submit `Solution.tla`, `Solution.cfg`, `submission.json`, and
optional local helper modules. Direct TLA+ and PlusCal are both supported.
