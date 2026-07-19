# Source and rights audit

The protocol was checked against Ongaro and Ousterhout's primary
[USENIX ATC paper](https://www.usenix.org/conference/atc14/technical-sessions/presentation/ongaro)
and Diego Ongaro's pinned
[`raft.tla`](https://github.com/ongardie/raft.tla/blob/6ecbdbcf1bcde2910367cdfd67f31b0bae447ddd/raft.tla)
artifact.

The artifact explicitly declares CC BY 4.0 and is indexed by the official
TLA+ Examples corpus at revision
[`47b0e2cc0268836b89f5ce451f38e5df5f1cf773`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/raft/README.md).

Archived evidence:

- paper SHA-256:
  `5a5c679b6a7c88007faeff8c3eef19a77e9e5caa8bd7390922584fe8ecf0ce1f`;
- artifact SHA-256:
  `2cf54dbedc5d81f3b108596a24644279a3bbc94cc0980108ee51590c7461cc3b`;
- official index SHA-256:
  `445bf8a49650055c383914785641660bc659e8fdd6a28dcad36f651f23eec4ae`.

The new oracle preserves RequestVote log freshness, one durable vote per term,
AppendEntries prefix validation and truncation, current-term commit, election
and commit history, crash persistence, and arbitrary message ordering. It
adds finite bounds and explicit apply/recovery transitions. It excludes
membership changes, snapshots, joint consensus, pre-vote, leases, and
implementation-specific optimizations.
