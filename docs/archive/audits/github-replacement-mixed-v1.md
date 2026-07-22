# GitHub audit: mixed replacement candidates

Date: 2026-07-22

## Result

This pass audited six repositories and admitted no new task. Several models are
technically interesting, but each repository fails at least one required source
gate.

| Repository | Best relevant lineage | Result | Main reason |
|---|---|---|---|
| [FedericoPonzi/tla-plus-specs](https://github.com/FedericoPonzi/tla-plus-specs/tree/fc3274ef0fa21d8900bc9e85b0c5e761e130ca71) | Three-phase commit | Reject | No license |
| [statechannels/tla-specs](https://github.com/statechannels/tla-specs/tree/6d7227e2d18331c7a415b27cada2639557e99d48) | ForceMove state channel | Reject | No license |
| [timescale/promscale_specs](https://github.com/timescale/promscale_specs/tree/20fcc7baaccce72be131c762bdac05e96c98c342) | Promscale series cache | Reject | Pinned run exceeds 120 seconds; stale PlusCal translation warning |
| [nano-o/semitopological-consensus](https://github.com/nano-o/semitopological-consensus/tree/5b40cd4da0468c57b199afa642e775ead0d0286d) | Semitopological Byzantine consensus | Reject | No license; consensus and voting models are marked work in progress |
| [mryndzionek/tlaplus_specs](https://github.com/mryndzionek/tlaplus_specs/tree/4984ba698693b169a9ecf797f28ef4c8c3e628ab) | Deadline scheduler and watchdog | Reject | No license; docs are mostly diagrams |
| [Cjen1/u2pc-tla](https://github.com/Cjen1/u2pc-tla/tree/c7fc509627ccddcd2d1feb9765f5749b349414a7) | Unanimous 2PC recovery | Reject | README has commands but no protocol description |

No new TLC run was started. The policy says to run TLC only after all static
checks pass. Promscale was already tested at the same pinned commit, root, and
config. That run had about 10.8 million generated states and 2.9 million
distinct states near 125 seconds, so repeating it would not change the decision.

## Per-repository findings

### FedericoPonzi/tla-plus-specs

The repository contains 2PC, 3PC, Chandy-Lamport snapshot, Lamport logical-clock
mutual exclusion, Raft, and Voldemort models. The 3PC model is the strongest new
lineage: its config checks safety and termination, and its README explains the
partition limitation. However, the pinned tree has no license. Public GitHub
access is not permission to redistribute the oracle.

There are also source-level defects that matter after the license issue. The
chain-replication source and config are empty. The Voldemort config checks no
meaningful correctness property. 2PC and Raft duplicate lineages already in the
source pool. The Chandy-Lamport model was already found in an earlier audit.

### statechannels/tla-specs

This model describes the ForceMove/Nitro state-channel dispute protocol. The
`Success.cfg` configuration checks type safety, anti-griefing, and several
progress properties. `EveDoesntFrontRun.cfg` is intentionally expected to fail
and documents a front-running trace. This is useful adversarial protocol
behavior, although it is less central to classic distributed systems than most
target tasks.

The repository has good prose but no license, so it cannot be admitted.

### timescale/promscale_specs

This is an independent storage-cache lineage with ingest workers, refresh
workers, background workers, epochs, foreign-key safety, and progress for new
series. It has an Apache-2.0 license and useful documentation.

The exact commit was already audited. SANY reported that the checked-in PlusCal
translation was older than the algorithm, and the unchanged config exceeded the
120-second screening limit. We did not change constants or repair the
translation because that would stop being an unchanged upstream oracle.

### nano-o/semitopological-consensus

The repository adapts Bracha broadcast, voting, and consensus to semitopologies
used in federated Byzantine agreement. The Bracha config has meaningful
agreement and validity checks. It is a topology variant of the Bracha lineage,
not a wholly unrelated broadcast family. The consensus and voting work is
explicitly marked as in progress, and their configs do not expose a clean final
correctness package.

The pinned tree also has no license, which is enough to reject all three roots.

### mryndzionek/tlaplus_specs

`Scheduler.tla` checks that deadlines are not missed. `Watchdog.tla` models
components that run or crash and checks that the watchdog eventually resets
them. These may be distinct scheduling and recovery lineages. Chameneos and
Cigarette Smokers are duplicates of existing TLA+ Examples sources.

The repository describes itself as mostly for learning. Its Scheduler and
Watchdog README sections contain images but almost no operational prose. It
also has no license. We cannot turn these models into standalone NL tasks
without inferring protocol behavior from the TLA+ code.

### Cjen1/u2pc-tla

This MIT-licensed model checks recovery serializability for three overlapping
transactions over three replicated shards. It includes coordinator reads,
locks, commits and aborts, plus replica lock and unlock actions. This is a useful
semantic variant of ordinary 2PC.

The README contains only the title and simulation commands. It does not explain
the algorithm, state, fault and recovery assumptions, or the intended property.
The generated TLA2TeX file is a rendering of the source, not independent prose.
Using the source itself to reconstruct the prompt would fail the prompt
suitability rule. We therefore stopped before TLC.

## Authorship and duplication checks

The full available histories at the pinned commits were checked for common AI
author and co-author markers. None were found. This is negative marker evidence,
not proof of human authorship.

Lineage checks also prevent task-count inflation:

- 2PC, Raft, Chameneos, and Cigarette Smokers are already represented.
- Semitopological Bracha broadcast is a useful topology variant, but remains
  related to existing Bracha tasks.
- Unanimous 2PC changes recovery and serializability semantics, so it could be a
  variant if upstream documentation is added later.

The exact paths, hashes, properties, immutable links, and rejection codes are in
[`registry/github-audit-replacement-mixed-v1.yaml`](../../registry/github-audit-replacement-mixed-v1.yaml).
