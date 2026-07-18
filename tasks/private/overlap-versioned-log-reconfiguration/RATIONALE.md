# Versioned overlap reconfiguration with replicated logs

## Summary

This task composes replicated-log election and commitment with a logless,
version-tagged membership protocol. Reconfiguration is admitted only after
old-configuration state is confirmed and all old/new strict majorities
intersect.

## Why selected

It exercises the central difficulty of production reconfiguration: membership
state, election state, and committed application state evolve independently
but their safety arguments are coupled. Unlike the existing one-decree
`quorum-reconfiguration` task, this task includes per-node configuration
versions, stale installations, divergent logs, rollback, leader failover, and
leader completeness.

## Key semantic discriminators

High-value near misses include comparing configuration version before term,
accepting equal or stale installations, checking only one convenient old/new
quorum instead of all quorum pairs, electing from a stale configuration,
reconfiguring without proving current-term commitments durable in the old
membership, committing an older-term entry directly, erasing durable state on
recovery, and omitting candidate-declared replication or commit fairness.

## Provenance

The task is paper-derived with a new hidden oracle, informed by the authors'
executable TLA+ specifications for MongoRaftReconfig. The authoritative
supplementary archive is Zenodo record 5715511, licensed CC BY 4.0. Election,
log, commitment, configuration-tag, overlap, and installation rules map to that
artifact; explicit crash-recovery and benchmark fairness are newly authored
semantics. The task is therefore deliberately not classified artifact-backed.
The prompt is CC BY 4.0 and benchmark code is Apache-2.0.

## References

- [Schultz et al., “Design and Analysis of a Logless Dynamic Reconfiguration Protocol,” OPODIS 2021](https://doi.org/10.4230/LIPIcs.OPODIS.2021.26)
- [Licensed TLA+ supplementary artifact, Zenodo record 5715511](https://doi.org/10.5281/zenodo.5715511)
- [Formal Verification of a Distributed Dynamic Reconfiguration Protocol, CPP 2022](https://doi.org/10.1145/3497775.3503688)
