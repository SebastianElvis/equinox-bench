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

## Provenance

The task is artifact-backed by the Raft TLA+ lineage associated with Ongaro's
work and is curated under CC BY 4.0 for the prompt. The benchmark oracle and
behavioral evidence are newly maintained Apache-2.0 artifacts.

## References

- [Ongaro's Raft TLA+ specification](https://github.com/ongardie/raft.tla/tree/6ecbdbcf1bcde2910367cdfd67f31b0bae447ddd)
- [Raft dissertation](https://web.stanford.edu/~ouster/cgi-bin/papers/OngaroPhD.pdf)
