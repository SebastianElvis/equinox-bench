# Versioned overlap reconfiguration with replicated logs

## Model

`Node` is a finite set containing at least three processes, `Value` is a
finite nonempty set, and `InitialMembers` is a nonempty subset of `Node`.
`MaxTerm`, `MaxConfig`, and `MaxLog` bound election terms, configuration
versions, and log length. A quorum of a membership is any subset containing
strictly more than half of that membership.

Each process maintains a local configuration tagged by an ordered pair:
configuration term first, then configuration version. A tag is newer when its
term is greater, or when the terms are equal and its version is greater.

## State

Expose exactly the variables and types in the task manifest. Election term,
log, local membership, and both configuration-tag components are durable.
Role is volatile. `committed` contains records identifying a log index, the
entry's term, and its value.

Initially all processes are running followers in term zero. Every log is
empty. Every process stores `InitialMembers` with tag term zero and version
one. No entry is committed and no crash budget has been used.

## Communication

Communication is abstracted into atomic receipt actions. There is no FIFO
channel and no message buffer. A sender and receiver involved in replication,
term propagation, or configuration installation must both be running.
Duplicate receipts that would make no state change are disabled.

## Transitions

- `Elect(candidate, voters)` chooses a strict-majority subset of the
  candidate's installed membership. The candidate and every voter must be
  running, the candidate must belong to its own membership, and the candidate
  must be a member of `voters` so its durable term is updated with the quorum.
  The new term is the candidate's current term plus one and must not exceed `MaxTerm`.
  Every voter must still have a smaller term, must not have a configuration
  newer than the candidate's, and must not have a log fresher than the
  candidate's. Log freshness compares last entry term first and log length
  second. Atomically set every voter's term to the new term and role to
  follower, make the candidate the leader in that term, and stamp the
  candidate's configuration term with the new election term. Logs,
  membership sets, configuration versions, and commitments do not change.
- `AppendEntry(leader, value)` requires a running leader below `MaxLog`. Append a
  record carrying the leader's current positive term and `value`.
- `Replicate(leader, follower)` requires distinct running processes in the
  same term, with the source a leader and destination a follower. The
  destination log must be a strict prefix of the leader log. Copy exactly the
  next entry.
- `Rollback(follower, source)` requires distinct running processes in the same
  term, a follower with a nonempty log, and a source leader whose log conflicts
  with the follower's log. Remove exactly the follower's last entry.
- `Commit(leader, voters)` certifies the leader's last log entry. The entry
  must have the leader's current term, and `voters` must be a strict majority
  of the leader's installed membership. Every voter must be running in that
  same term and contain the identical entry at that index. Add the
  corresponding index/term/value record to `committed`; do not add a duplicate.
- `Reconfigure(leader, newMembers)` is local to a running leader. The new set
  is nonempty, contains that leader, and the configuration version can still
  increase. A strict majority of the old membership must be running and store
  the leader's exact configuration tag, and a strict majority must also be in
  the leader's election term. Every old majority must intersect every majority
  of `newMembers`. In addition, every entry committed in the leader's current
  term must already be present, with voters in that term, on some strict
  majority of the old membership. Increase only the leader's configuration
  version, stamp its configuration term with its current term, and replace its
  local membership. This action does not change logs, roles, election terms,
  or commitments.
- `InstallConfig(source, destination)` requires distinct running processes,
  the destination to be a follower, and the source's configuration tag to be
  strictly newer. Copy the source's membership and both tag components
  atomically. A stale or equal tag is ignored by disabling the action.
- `ObserveTerm(source, destination)` requires distinct running processes and
  a strictly greater source term. Copy that term to the destination and force
  the destination to follower without changing any durable log or
  configuration state.
- `Crash(node)` consumes one remaining fault unit, removes a running process
  from `up`, and clears its volatile leadership role. All durable state
  survives.
- `Recover(node)` adds a crashed process to `up` as a follower. It preserves
  its term, log, membership, configuration tag, and all commitments.

Every transition leaves all unmentioned state unchanged.

## Faults

Processes use crash-recovery faults. A bounded crash may occur at any time;
recovery is unbounded. Storage is durable. There are no Byzantine faults.

## Fairness

For every ordered pair of distinct processes, forward log replication,
one-entry conflict rollback, configuration installation, and larger-term
observation are weakly fair. For every process, the aggregate commit action
over all possible voter quorums is weakly fair. Elections, appends,
reconfigurations, crashes, and recoveries have no fairness requirement.

## Properties

`Safety` includes exact type correctness, at most one running leader in any
term, leader completeness for every committed entry from an earlier or equal
term, and state-machine safety: two committed records at the same log index
must carry the same term and value.

`Liveness` states that a continuously enabled current-term commit certificate
is eventually recorded. It is conditional on the required weak fairness and
does not promise election, client admission, recovery, or permanent
availability.

## Observable Interface

Use every variable, action signature, and required operator exactly as
declared in `task.yaml`. Auxiliary variables and helper operators are allowed.

## Deliverables

Submit the standard direct-TLA+ or PlusCal package.
