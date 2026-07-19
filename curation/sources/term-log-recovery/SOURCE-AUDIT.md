# Recoverable term-and-log replication: source and rights audit

## Primary sources

- Diego Ongaro, [formal TLA+ specification for the Raft consensus
  algorithm](https://github.com/ongardie/raft.tla/tree/6ecbdbcf1bcde2910367cdfd67f31b0bae447ddd),
  revision `6ecbdbcf1bcde2910367cdfd67f31b0bae447ddd`.
- Diego Ongaro and John Ousterhout, [“In Search of an Understandable
  Consensus Algorithm”](https://raft.github.io/raft.pdf), USENIX ATC 2014.
- Diego Ongaro, [*Consensus: Bridging Theory and
  Practice*](https://web.stanford.edu/~ouster/cgi-bin/papers/OngaroPhD.pdf),
  PhD dissertation, Stanford University, 2014.

The pinned repository identifies itself as a formal TLA+ specification of
Raft, points to the dissertation's correctness chapter and formal
specification, and licenses the work under CC BY 4.0.

## Relationship to the sources

This benchmark is artifact-derived but uses a new oracle. It preserves Raft's
term-based election, one vote per term, log-freshness test, strong-leader log
flow, prefix repair, current-term restriction on direct commit advancement,
majority thresholds, and persistent term/vote/log state across recovery.

It is not a verbatim copy or exact refinement of Ongaro's `raft.tla`.
Vote requests and append RPC messages are abstracted into atomic actions;
replication transfers at most one entry; bounds replace unbounded terms and
logs; and `elected`/`committed` histories make safety outcomes directly
observable. Randomized timeout durations, client retry/deduplication,
membership change, snapshotting, and state-machine application are outside the
task. The task must therefore be reported as `new_oracle`, not as the original
artifact's oracle.

## Why selected

Raft combines several semantic dimensions that NL-to-TLA+ agents often model
independently but struggle to compose: persistent and volatile recovery state,
term-scoped voting, log-order comparison, quorum intersection, follower prefix
repair, leader step-down, and conditional liveness. The official TLA+ artifact
provides unusually strong provenance, while the benchmark abstraction remains
small enough for exhaustive TLC checks. Realistic mistakes—double voting,
stale-log voting, wrong cursor initialization, missing backtracking, old-term
commitment, or erased persistent state—produce short distinguishing traces.

## Semantic audit

- A timeout strictly increments the term and persists the self-vote.
- A voter may grant at most one candidate per term and rejects a less
  up-to-date log.
- Leadership requires a strict majority and records the term/leader pair.
- Client entries carry the leader's current term.
- Failed prefix checks decrement only the relevant replication cursor.
- Successful replication truncates a conflicting suffix and transfers at most
  one leader entry.
- Direct commit advancement requires majority replication of a current-term
  entry; older entries may join the committed prefix only behind it.
- Recovery preserves `term`, `votedFor`, and `log`, while resetting volatile
  role, commit progress, votes, and replication cursors.
- Replication and commit advancement carry the stated weak-fairness
  obligations; elections, clients, crashes, and recovery remain unfair.

## Rights

The pinned source artifact is CC BY 4.0 as stated in its README. The benchmark
prompt and rationale are newly authored under CC BY 4.0. The new bounded
oracle, PlusCal realization, witnesses, mutants, and curation evidence are
Apache-2.0 benchmark material. The paper and dissertation remain under their
respective publication rights and are linked rather than redistributed here.

## Disposition

Selected for the private pilot as an expert consensus/recovery task.
Networkless Docker verification is complete; independent expert review remains
pending.
