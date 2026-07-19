# Recoverable term-and-log replication

## Model

`Server` and `Value` are finite nonempty sets. `Nil` is not a server.
`MaxTerm > 0` and `MaxLog > 0` bound the model. A log entry is a record
`[term |-> t, value |-> v]`. A strict majority is any subset of `Server` whose
cardinality is more than half of `Cardinality(Server)`.

Use these exact public type aliases:

```tla
Role == {"follower", "candidate", "leader"}
Entry == [term : 1..MaxTerm, value : Value]
ElectionRecord == [term : 1..MaxTerm, leader : Server]
CommitRecord == [index : 1..MaxLog, entry : Entry]
```

All three roles are the exact quoted TLA+ strings above. `Nil` is the supplied
model constant, not the string `"Nil"`. The exact observable variables and
action signatures are declared in `task.yaml`. State is split into persistent state (`term`,
`votedFor`, and `log`), volatile per-server state (`role`, `commitIndex`,
`votes`, `nextIndex`, and `matchIndex`), availability (`up`), and two monotone
history variables (`elected` and `committed`).

Initially every server is up, is a follower in term zero, has voted for `Nil`,
and has an empty log. Commit and match indices are zero, next indices are one,
vote sets and both histories are empty.

## Elections

- `Timeout(s)` requires an up follower or candidate with `term[s] < MaxTerm`.
  It increments that server's term, makes it a candidate, persists a self-vote,
  and resets its collected votes to `{s}`. Other state is unchanged.
- A candidate log is at least as up to date as a voter log when its last entry
  has a greater term, or both last terms agree and its length is at least the
  voter's length. The last term of an empty log is zero.
- `GrantVote(c,v)` requires distinct up servers, candidate role at `c`,
  `term[c] >= term[v]`, an up-to-date candidate log, and that after adopting a
  higher term if necessary the voter has either no vote or already voted for
  `c`. The voter adopts `term[c]`, becomes a follower, persists its vote for
  `c`, and is added to `votes[c]`. Re-granting an already collected vote is
  disabled.
- `BecomeLeader(c)` requires an up candidate whose `votes[c]` is a strict
  majority. It makes `c` leader, initializes every `nextIndex[c][f]` to one
  beyond the leader's log, sets every `matchIndex[c][f]` to zero except the
  leader's own match to its log length, and adds
  `[term |-> term[c], leader |-> c]` to `elected`.

## Logs and replication

- `AppendClient(l,value)` requires an up leader and room below `MaxLog`. It
  appends `[term |-> term[l], value |-> value]` only to that leader's log and
  updates its own match index to the new length.
- `Replicate(l,f)` requires distinct up servers and leader role at `l`.
  If `term[f] > term[l]`, the leader adopts the follower's term, becomes a
  follower, clears its persisted vote, and no log or replication cursor
  changes.
  Otherwise the follower adopts the leader's term and follower role; it clears
  its persisted vote only when the term increased. Let `n` be
  `nextIndex[l][f]`.
  If `n > 1` and the follower lacks the leader's entry at `n-1`, the action
  decrements only that replication cursor (besides the term/role adoption).
  If the prefix matches, at most one leader entry is transferred: when
  `n <= Len(log[l])`, truncate the follower after `n-1` and append the leader's
  entry at `n`; otherwise this is a heartbeat and the follower log is
  unchanged. Set the follower match to the resulting matched leader prefix,
  advance its next index to one beyond that prefix, and advance the follower's
  commit index to the smaller of the leader commit and its resulting log
  length.
- `AdvanceCommit(l)` requires an up leader and at least one index greater than
  its current commit index that is stored at the leader and matched by a strict
  majority (counting the leader). The greatest such index is eligible only if
  its log entry belongs to the leader's current term. Advance to that greatest
  eligible index and add every newly committed `(index, entry)` pair to
  `committed`. Older-term entries may become committed as part of this prefix,
  but an older-term index alone may not justify advancement.

## Crash recovery

- `Crash(s)` requires `up[s]` and changes only `up[s]` to false.
- `Recover(s)` requires a down server. It makes the server up and a follower,
  resets its commit index to zero, clears its collected votes, resets all its
  next indices to one and match indices to zero, and preserves its term,
  persisted vote, log, and both global histories.
- Every non-crash action requires all directly participating servers to be up.

## Properties and fairness

`Safety` is the conjunction of:

1. no two different servers ever appear in `elected` for the same term;
2. no two different entries ever appear in `committed` for the same index;
3. every server's committed prefix fits inside its log.

Weak fairness is required for every `Replicate(l,f)` and every
`AdvanceCommit(l)` action. Other actions are unfair.

For each leader and each particular strict-majority set, `Liveness` says: if
the leader has an uncommitted log suffix, its last entry belongs to its current
term, and every member of that majority is up, eventually its whole current log
is committed, or the leader crashes, ceases to be leader, or some member of
that particular majority goes down.

`StateConstraint` is `TRUE`; the constants and action guards already bound the
state space.

## Deliverables

Define the required operators and exact observable API. Auxiliary variables
and helpers are allowed. Submit `Solution.tla`, `Solution.cfg`, and
`submission.json`.
