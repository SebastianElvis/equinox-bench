# Curator fact sheet

- Source: OPODIS 2021 MongoRaftReconfig paper and Zenodo 5715511 TLA+ artifact.
- Venue/year: OPODIS 2021 (published 2022).
- Artifact license: CC BY 4.0 according to the authoritative Zenodo metadata.
- System model: asynchronous replicated log plus independently versioned local membership; crash-recovery extension with durable state.
- Safety claims: election uniqueness, leader completeness, state-machine safety, and quorum-overlap preservation.
- Liveness scope: continuously enabled replication, rollback, configuration installation, term propagation, and commit under weak fairness.
- Finite abstraction: three nodes, one or two terms, one bounded log entry, one bounded crash.
- Existing-lineage distinction: per-node configuration tags and full log/election composition rather than one-decree two-stage quorum installation.
- Admission score: operational completeness 3, semantic richness 3, bounded modelability 3, oracle evidence 3, contamination resistance 2; total 14/15.
- Artifact URL: https://doi.org/10.5281/zenodo.5715511
- Paper URL: https://doi.org/10.4230/LIPIcs.OPODIS.2021.26
- Archived paper SHA-256: `9054d61e8d17a22937a22e699e4d37bd0841fcf3c0dbe63edaba702ffa09d075`.
- Zenodo artifact ZIP SHA-256: `efaba55ebfd19009f5e417754865c3db0dcb408fa8bf05a3a56a0354daa07396`.
- Zenodo artifact ZIP recorded MD5: `47f48c703bb45da87015ec2dcd439ebc`.
- Archived Zenodo metadata SHA-256: `78899936e9600f0005d9c30c40e5fd5bb78c891f243a905039b5b5af4481d4fc`.

## Exact source mapping and provenance boundary

- `Elect` maps to `BecomeLeader` in both `MongoStaticRaft.tla` and
  `MongoLoglessDynamicRaft.tla`; synchronized election maps to `JointNext` in
  `MongoRaftReconfig.tla`.
- `AppendEntry`, `Replicate`, `Rollback`, and `Commit` map respectively to
  `ClientRequest`, `GetEntries`, `RollbackEntries`, and `CommitEntry` in
  `MongoStaticRaft.tla`.
- `Reconfigure` maps to `Reconfig` plus `ConfigQuorumCheck`,
  `TermQuorumCheck`, `QuorumsOverlap`, and the composition-level
  `OplogCommitment` guard.
- `InstallConfig` maps to `SendConfig` and its `IsNewerConfig` lexicographic
  comparison.
- `ObserveTerm` maps to `UpdateTerms`, synchronized by the composition.
- `OneRunningLeaderPerTerm`, `LeaderCompleteness`, and `StateMachineSafety`
  map to the artifact properties `OnePrimaryPerTerm`, `LeaderCompleteness`,
  and `StateMachineSafety`.
- The retained disjoint-majority witness continues beyond reconfiguration to
  two later-term elections: a singleton new configuration and a majority of
  the old configuration elect distinct running leaders in the same term.
- `Crash`, `Recover`, the `up` and `faultsUsed` variables, and all explicit
  weak-fairness obligations are benchmark-designed extensions. The licensed
  artifact has no explicit crash/recovery action or availability variable.
  Consequently this task is classified `new_oracle`, not artifact-backed.
