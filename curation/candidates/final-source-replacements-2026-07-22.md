# Final source replacement search, 2026-07-22

## Scope

This search targets the scored tasks that still need replacement: three
consensus or state-machine replication tasks and two reconfiguration or
topology tasks. The user allows category counts to move so that the benchmark
can reach 150 calibrated tasks sooner.

The search applies the current source rules:

- use an immutable upstream commit;
- use the exact upstream TLA+ root and finite config;
- require a configured invariant or temporal property beyond type checking;
- require clear license evidence;
- run the unchanged model with the pinned benchmark TLC tool;
- do not add transitions, properties, constants, bounds, or config options.

## Release-ready candidates and one private lead

Five candidates can fill open slots quickly. MongoDB is a strong technical
lead, but it is not release-ready until redistribution rights for its wrapper
and config are clear. The distributed candidates preserve more of the original
mix. The concurrent candidates require quota changes.

| Rank | Candidate | Best open slot | Exact source evidence | Exact TLC evidence | Main caution |
|---:|---|---|---|---|---|
| 1 | MongoDB replica-set reconfiguration | reconfiguration/topology | [commit](https://github.com/mongodb/mongo/tree/55c106b5f41da165e72bcfcbc9cbc731e2987c17/src/mongo/tla_plus/Replication/MongoReplReconfig), [root](https://github.com/mongodb/mongo/blob/55c106b5f41da165e72bcfcbc9cbc731e2987c17/src/mongo/tla_plus/Replication/MongoReplReconfig/MCMongoReplReconfig.tla), [config](https://github.com/mongodb/mongo/blob/55c106b5f41da165e72bcfcbc9cbc731e2987c17/src/mongo/tla_plus/Replication/MongoReplReconfig/MCMongoReplReconfig.cfg), [protocol](https://github.com/mongodb/mongo/blob/55c106b5f41da165e72bcfcbc9cbc731e2987c17/src/mongo/tla_plus/Replication/MongoReplReconfig/MongoReplReconfig.tla) | Passed in 4 min 5 s with 2 workers and 4 GiB: 41,496,087 generated states, 2,413,165 distinct states, depth 30. The config checks `ElectionSafety` and `NeverRollbackCommitted`. | The protocol module has a CC BY 3.0 header. The model-checking wrapper and config have no file header. Keep the task private or link to upstream until redistribution rights are reviewed. |
| 2 | TLA+ Examples Byzantine Paxos vote proof | consensus/SMR variant | [commit](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos), [root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/VoteProof.tla), [config](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/VoteProof.cfg), [MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md) | Fresh exact run passed in 3 s: 318,877 generated states, 6,962 distinct states, depth 15. It checks `VInv1` through `VInv4` and refinement with `Refines`. | The slate already has two Byzantine Paxos tasks. Count this as a semantic variant, not a new lineage. Its exact dependency closure includes separately pinned TLAPM and CommunityModules files. |
| 3 | CCF single-node transaction consistency | consensus-slot quota change to storage/consistency | [commit](https://github.com/microsoft/CCF/tree/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency), [root](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MCSingleNode.tla), [config](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MCSingleNode.cfg), [Apache-2.0 license](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/LICENSE) | Fresh exact run passed in 2 s: 88,557 generated states, 63,449 distinct states, depth 15. The config checks 12 non-type consistency and serializability invariants. | The slate already has CCF multi-node consistency. Treat this source as a different semantic surface in the same project, not an independent repository lineage. |
| 4 | Turso SQLite WAL transactions | consensus-slot quota change to concurrent transactions | [commit](https://github.com/tursodatabase/turso/tree/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx), [root](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx/SqliteTx.tla), [config](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx/SqliteTx.cfg), [MIT license](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/LICENSE.md) | Existing pinned exact run passed in 29 s: 16,473,921 generated states, 1,750,336 distinct states, depth 24. It checks four transaction properties. | This changes both the domain and category of the replaced task. It is an independent, previously unselected lineage. |
| 5 | cactus-rt real-time double buffer | topology-slot quota change to concurrent data structures | [commit](https://github.com/cactusdynamics/cactus-rt/tree/1ac871c818d4698684461e9fdbb6555c59cf549b/tla/double_buffer/original), [root](https://github.com/cactusdynamics/cactus-rt/blob/1ac871c818d4698684461e9fdbb6555c59cf549b/tla/double_buffer/original/double_buffer.tla), [config](https://github.com/cactusdynamics/cactus-rt/blob/1ac871c818d4698684461e9fdbb6555c59cf549b/tla/double_buffer/original/double_buffer.cfg), [MPL-2.0 license](https://github.com/cactusdynamics/cactus-rt/blob/1ac871c818d4698684461e9fdbb6555c59cf549b/LICENSE) | Existing pinned exact run passed in 1 s: 9,026 generated states, 4,904 distinct states, depth 48. The model contains three checked assertions about torn values and monotonic data. | This changes both the domain and category of the replaced task. It is an independent, previously unselected lineage. |
| 6 | TLA+ Examples Nano blockchain | topology-slot quota change to storage/replication | [commit](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/NanoBlockchain), [root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/NanoBlockchain/MCNano.tla), [config](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/NanoBlockchain/MCNanoSmall.cfg), [MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md) | Fresh unchanged run passed in under 1 s with 8 workers and 16 GiB: 6,083 generated states, 3,003 distinct states, depth 7. The exact config checks `TypeInvariant` and the protocol-specific `SafetyInvariant`. The upstream manifest records the same successful state counts. | The source describes an outdated Nano protocol and shares the TLA+ Examples project with other tasks. Count it as a new semantic surface, not a new repository lineage. File history is from January 2023. |

Recommended fast allocation:

1. Replace the two topology defects with cactus double buffer and Nano
   blockchain. Keep MongoDB as a private lead until its wrapper/config license
   is cleared.
2. Replace the three VSR defects with Byzantine Paxos vote proof, CCF
   single-node consistency, and Turso SQLite transactions.
3. Record the quota changes. Do not count the two related-project tasks as new
   independent lineages.

This allocation favors exact executable sources over the old percentage
targets. Five sources are release-ready and already have complete exact-run
evidence. MongoDB has complete runtime evidence but remains a private lead.

## Important rejected or deferred results

| Source | Decision | Evidence |
|---|---|---|
| [Oxia replication](https://github.com/oxia-db/oxia/tree/9011f11ffee385e6133b43e72ab5f3796768689e/tlaplus) | Reject | The exact config parsed and explored more than 15 million distinct states, but then reached an exact-source deadlock after 11 min 32 s. The config does not disable deadlock checking. Do not repair it. |
| [Ceph consensus](https://github.com/afonsonf/ceph-consensus-spec/tree/9000a6dea1e14b6ef48550e97bdfa0beb6ec2741/src) | Reject for fast fill | MIT, exact config, and meaningful `Inv`, but the exact run did not finish in 10 minutes. It had more than 28 million distinct states with a growing queue when stopped. |
| [Raft with membership changes](https://github.com/dranov/raft-tla/tree/28adb811be18987ebcaa6a58b5ad25254c77214a/tlc_membership) | Reject for fast fill | CC BY 4.0 and eight configured Raft invariants, but the unchanged run did not finish during screening. It had 4.34 million distinct states and a growing queue after about 6 minutes when stopped. |
| [Promscale cache](https://github.com/timescale/promscale_specs/tree/20fcc7baaccce72be131c762bdac05e96c98c342) | Reject | Apache-2.0 and meaningful properties, but SANY says the checked-in PlusCal translation is stale. The exact run also remained large. Do not translate or repair it. |
| [Vanlightly SWIM](https://github.com/Vanlightly/formal-methods-playground/tree/eddff6d011fcfb8dc8583ae2c317a8432bc15801/tla/swim) | Reject | Mature MIT source and exact configs, but the inspected config has only a `POSTCONDITION`; it does not configure an invariant or temporal property for exhaustive correctness checking. |
| [memberlist-plumtree](https://github.com/johnnywale/memberlist-plumtree/tree/4e08c675d4209065cb811af6d6b6ff4c33b11243/spec) | Reject for official eval | Exact config and Apache/MIT licenses, but the TLA+ path appears in one recent 2026 commit. Human-only authorship cannot be established well enough for an eval of current agents. |
| [Colibri gossip](https://github.com/erewok/colibri/tree/df77c739a7966c4b385ac9e04715c408cdb2914b/tla) | Reject for official eval | Exact config and MPL-2.0 license, but the TLA+ path begins in one 2026 commit. Treat it as contamination risk. |
| [Informal Systems crosslink](https://github.com/informalsystems/crosslink-spec/tree/8edc3e941fb45b32b7b68e3204e8df8330bcd43a/src) | Reject | The generated TLA+ root imports `Apalache` and `Variants`, but the exact repository does not contain those modules. It is not a self-contained TLC source/config pair. |
| Neumann Raft and membership | Reject for official eval | Apache/MIT project licenses and strong configs, but all TLA+ files arrived in one February 2026 commit. This is too close to the evaluated model period and has no auditable incremental source history. |
| Alpenglow verification | Reject | It has a finite config and safety invariants, but the repository has no license file. |

## Local evidence

The fresh runs used `tla-agent-bench:semantic-current`, TLA+ Tools 1.7.4,
two TLC workers, and a 4 GiB Java heap. This is stricter than the benchmark's
generous 8 CPU and 16 GiB source-diagnostic profile. Runtime results are source
diagnostics only. They are not benchmark correctness scores.
