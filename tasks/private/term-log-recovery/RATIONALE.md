# Term-based replicated log with recovery

## Summary

Servers elect leaders by term, replicate log entries with prefix repair,
advance commit indices using majority evidence, and crash and recover while
preserving designated persistent state.

## Why selected

This task represents the consensus and state-machine-replication core of the
benchmark. It exercises persistent versus volatile state, elections, quorum
reasoning, log matching, backtracking, commitment, and recovery in one
multi-phase protocol.

## Key semantic discriminators

Votes are term-scoped and log-freshness guarded; leaders initialize replication
cursors correctly; failed append exchanges backtrack rather than overwrite
arbitrarily; only current-term majority replication advances commitment; and
recovery resets volatile state without erasing terms, votes, or logs.

## Exact observable contract

The task publishes exact `Role`, `Entry`, `ElectionRecord`, and `CommitRecord`
aliases. Roles are the quoted strings `"follower"`, `"candidate"`, and
`"leader"`; `Nil` is a model constant rather than the quoted string `"Nil"`.
Eleven observable variables separate availability, persistent state, volatile
state, replication cursors, and monotone election/commit histories. Eight
parameterized actions expose the ordering boundaries used by the mutation
suite.

## Provenance

The task is derived from the Raft paper and Ongaro's CC BY 4.0 TLA+ artifact,
but its bounded oracle is a newly authored abstraction rather than a copy or
exact transcription of `raft.tla`. It preserves the election, log-freshness,
prefix-repair, current-term commit, and crash-recovery discriminators needed
for this benchmark while replacing message sets with atomic exchanges. The
prompt is CC BY 4.0; the new oracle and behavioral evidence are Apache-2.0.

## References

- [Ongaro's Raft TLA+ specification](https://github.com/ongardie/raft.tla/tree/6ecbdbcf1bcde2910367cdfd67f31b0bae447ddd)
- [Raft dissertation](https://web.stanford.edu/~ouster/cgi-bin/papers/OngaroPhD.pdf)
