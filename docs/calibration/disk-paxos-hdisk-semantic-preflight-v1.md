# Disk Paxos HDisk semantic preflight v1

This milestone audits the last unattempted operator-resolution preflight in
`registry/next-semantic-binding-audit.yaml`. It uses only the immutable
TLA+ Examples import and its exact `MC_HDiskSynod.cfg`; it does not invent a
smaller scope, transition relation, or replacement operator.

The upstream configuration names `HInit` and `HNext`. A pinned SANY preflight
resolves both through the imported module closure and derives the nine exported
state variables. The same source/config audit resolves the parameterized
constant substitutions `Ballot <- BallotImpl` and
`IsMajority <- IsMajorityImpl`. The generated semantic wrapper imports
`FiniteSets` because the exact upstream `IsMajorityImpl` uses `Cardinality`.

## Result

Both semantic directions parse and begin TLC exploration, but neither
exhausts within the 60-second per-direction limit:

| Direction | Result | Initial states | Last recorded progress |
|---|---|---:|---:|
| Oracle behavior in candidate | timeout | 8 | 295,731 generated; 36,679 distinct |
| Candidate behavior in oracle | timeout | 8 | 303,349 generated; 37,448 distinct |

The result is frozen in
`registry/declared-surface-disk-paxos-hdisk-v1.json`. It is diagnostic only:
semantic equivalence was not established, and no semantic contract is
promoted. A future retry must use another exact upstream configuration; it may
not silently shrink this configuration.

## Source

- [Pinned executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/diskpaxos/MC_HDiskSynod.tla)
- [Pinned exact TLC configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/diskpaxos/MC_HDiskSynod.cfg)
- [Pinned upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/diskpaxos/README.md)
