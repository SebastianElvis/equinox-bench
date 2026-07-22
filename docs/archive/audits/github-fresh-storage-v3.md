# Fresh GitHub storage and replication audit v3

## Result

This search audited 13 GitHub repositories that were not present in earlier
GitHub audit registries or the current scored sources. Two exact source
surfaces pass every source-ready gate:

1. MongoDB secondary range-deletion safety and termination.
2. LinkedIn Venice LeapFrog replica-divergence detection.

The MongoDB surface is very small. It is suitable as an anchor task, but it is
not a hard replacement. LeapFrog is a stronger task. It combines asynchronous
replica histories, vector high-water marks, transient inconsistency, permanent
divergence, safety, and liveness.

No protocol transition, constant, invariant, configuration, or finite scope
was written or changed. TLC used the committed root and configuration. A
deadlock was treated as an error unless the committed config disabled the
check.

| Repository | Strongest surface | Exact Tools 1.7.4 result | Decision |
|---|---|---|---|
| [mongodb/mongo](https://github.com/mongodb/mongo/tree/ddcda7a3b670c3d3b7cbc08f912723fa3d2ba7af) | Secondary range deletion versus query snapshot advancement | Pass: 72 generated, 39 distinct, depth 8, 1 second | Recommend as a small anchor |
| [linkedin/venice](https://github.com/linkedin/venice/tree/2534e6acd6076ac000a8fc9b2b6d98f7e5724bd5) | LeapFrog divergence detection | Pass: 1,322,926 generated, 52,917 distinct, depth 7, 22 seconds | Recommend LeapFrog only |
| [muratdem/RaftLeaderLeases](https://github.com/muratdem/RaftLeaderLeases/tree/c773c123bdbbf9aeb18031feddd6b291317faf5e) | LeaseGuard linearizable reads over Raft | Timeout: 85,394,654 generated and 16,472,005 distinct at last progress | Reject: exceeds 600 seconds |
| [muratdem/MDBTLA](https://github.com/muratdem/MDBTLA/tree/39ba8ba327c57366e82f7aee970f2c1e366e94b7) | Replica-set read concerns and cross-shard snapshot isolation | Blocked by shipped CommunityModules Java overrides that target newer TLC internals | Reject for pinned Tools 1.7.4 |
| [oxia-db/oxia](https://github.com/oxia-db/oxia/tree/9011f11ffee385e6133b43e72ab5f3796768689e) | Election and replicated-log safety | Upstream says nontrivial scopes require simulation | Reject: not exhaustive-ready |
| [amazon-mq/rabbitmq-stream-s3](https://github.com/amazon-mq/rabbitmq-stream-s3/tree/5a9c659528d19fac245056076ecef5aed033daad) | Manifest and Osiris tiered replication | Upstream says both committed configs are too large for exhaustive checking | Reject: simulation-only and recent provenance |
| [drpcorg/chotki](https://github.com/drpcorg/chotki/tree/1f9812c22b0e92719cb4c03511a75c283e1579b1) | End-to-end sync, relay, reconnect, and batching | Not run | Reject: July 2026 provenance is unresolved |
| [tarantool/tarantool](https://github.com/tarantool/tarantool/tree/a142c3b308982c7dd6140253c8da188a274a1314) | WAL, relay, and transaction modules | No ready protocol root/config with a configured correctness property | Reject |
| [reddb-io/reddb](https://github.com/reddb-io/reddb/tree/b5406feb4cd21fae8715bd661a7ed45cfba6136e) | Replication safety envelope | Not run | Reject: June 2026 compressed provenance and BUSL complexity |
| [LabOverWire/MQDB](https://github.com/LabOverWire/MQDB/tree/77c58a2fd316049b5d6427f012b28d9130cb11dd) | Cluster-unique reconfiguration | Not run | Reject: actively changing July 2026 provenance is unresolved |
| [goetztj/LakeVilla](https://github.com/goetztj/LakeVilla/tree/8872fd9b09d85e1912e373ac0fad41c6b9082bd6) | Read- and write-optimized data lake models | Not run | Reject: repository license is missing |
| [hassard0/KesselDB](https://github.com/hassard0/KesselDB/tree/9a946b1165fbaa0f28c135b6351126e45ece173d) | VSR replication and MVCC | Not run | Reject: explicit Claude Opus 4.7 co-authorship |
| [quickwit-oss/quickwit](https://github.com/quickwit-oss/quickwit/tree/8c25901368163947ef391d972966cfe84f7b2e7a) | Time-windowed storage compaction | Not run | Reject: explicit Claude Opus 4.6 co-authorship |

## Recommended source 1: MongoDB secondary range deletion

- Root: [`MCRangeDeletionsSecondaryNodes.tla`](https://github.com/mongodb/mongo/blob/ddcda7a3b670c3d3b7cbc08f912723fa3d2ba7af/src/mongo/tla_plus/Sharding/RangeDeletionsSecondaryNodes/MCRangeDeletionsSecondaryNodes.tla)
- Protocol: [`RangeDeletionsSecondaryNodes.tla`](https://github.com/mongodb/mongo/blob/ddcda7a3b670c3d3b7cbc08f912723fa3d2ba7af/src/mongo/tla_plus/Sharding/RangeDeletionsSecondaryNodes/RangeDeletionsSecondaryNodes.tla)
- Config: [`MCRangeDeletionsSecondaryNodes.cfg`](https://github.com/mongodb/mongo/blob/ddcda7a3b670c3d3b7cbc08f912723fa3d2ba7af/src/mongo/tla_plus/Sharding/RangeDeletionsSecondaryNodes/MCRangeDeletionsSecondaryNodes.cfg)
- License: CC BY 3.0 US in both TLA+ source headers.
- Exact run: 72 generated states, 39 distinct states, depth 8, no error,
  one TLC second.

### What it is

The model captures a query on a MongoDB secondary while a range deletion is
applied. Two oplog-applier threads update and commit the deletion signal and
the deletion itself. A query advances its storage snapshot and must either
finish safely or be killed after its range preserver is invalidated.

### Why choose it

The model expresses a real production storage ordering problem. The config
checks type safety, query visibility, invalidation before deletion visibility,
eventual deletion, eventual invalidation, and termination. The protocol prose
is inside the source and is independent of the TLA+ formulas.

This task is small: only 39 distinct states are reachable. Use it as an anchor
or fast adapter test. Do not count it as evidence that the benchmark is hard.

## Recommended source 2: Venice LeapFrog

- Root: [`MCleapfrog.tla`](https://github.com/linkedin/venice/blob/2534e6acd6076ac000a8fc9b2b6d98f7e5724bd5/specs/TLA%2B/LeapFrog/MCleapfrog.tla)
- Protocol: [`leapfrog.tla`](https://github.com/linkedin/venice/blob/2534e6acd6076ac000a8fc9b2b6d98f7e5724bd5/specs/TLA%2B/LeapFrog/leapfrog.tla)
- Config: [`MCleapfrog.cfg`](https://github.com/linkedin/venice/blob/2534e6acd6076ac000a8fc9b2b6d98f7e5724bd5/specs/TLA%2B/LeapFrog/MCleapfrog.cfg)
- License: BSD-2-Clause.
- Exact run: 1,322,926 generated states, 52,917 distinct states, depth 7,
  no error, 22 TLC seconds.

### What it is

LeapFrog compares write-ahead logs from two replicas. It maintains a scan
position, per-writer high-water marks, and the latest observed record for each
key. It must identify permanent data divergence while allowing temporary,
eventually repaired differences in replica histories.

### Why choose it

This is not another consensus or leader-election task. It tests whether an
agent can formalize a storage diagnostics protocol with vector metadata,
asymmetric delivery, WAL scans, temporary conflict, and a final detection
decision. The committed config checks `MaxDiameter`, `Safe`, and `Live`.

The source history is from 2024 and has no evaluated-model authorship marker.
The root, dependency, config, and finite scope are complete and run unchanged.

## Important rejected sources

### Venice leader-follower and bounded collection

The [leader-follower model](https://github.com/linkedin/venice/tree/2534e6acd6076ac000a8fc9b2b6d98f7e5724bd5/specs/TLA%2B/LeaderFollower)
is well documented and checks eventual consistency. Its exact config did not
finish within 600 seconds. At the last complete progress report it had
45,782,193 generated states, 6,635,379 distinct states, depth 27, and 1,260,363
states queued. TLC was then checking a temporal property over 6,187,737
distinct states when the timeout stopped it. No finite scope was changed.

The [bounded collection CRDT](https://github.com/linkedin/venice/tree/2534e6acd6076ac000a8fc9b2b6d98f7e5724bd5/specs/TLA%2B/CRDT/BoundedCollection)
parses and reaches its completed state, but the exact config does not disable
deadlock checking. TLC reports deadlock after 82 generated and 34 distinct
states. The audit does not repair that config.

### Raft LeaseGuard

[`muratdem/RaftLeaderLeases`](https://github.com/muratdem/RaftLeaderLeases/tree/c773c123bdbbf9aeb18031feddd6b291317faf5e)
is an old, MIT-licensed, well-documented source. Its exact `mcLeaseGuard`
configuration checks `TypeOK`, log-index structure, one leader per term,
leader completeness, state-machine safety, and linearizable reads. SANY
passes unchanged.

The exact TLC run did not finish in 600 seconds. At its last progress report,
it had generated 85,394,654 states, found 16,472,005 distinct states, reached
depth 16, and still had 9,160,081 states queued. This source is semantically
strong but is not ready under the benchmark runtime gate.

### MDBTLA dependency incompatibility

[`muratdem/MDBTLA`](https://github.com/muratdem/MDBTLA/tree/39ba8ba327c57366e82f7aee970f2c1e366e94b7)
is one of the strongest semantic sources found. Its prose explains MongoDB
replica-set behavior, read and write concerns, rollback, cross-shard 2PC,
timestamp rules, snapshot isolation, and model-based tests. It also ships
finite configs and every dependency.

However, its committed CommunityModules jar contains Java override classes
built against newer TLC internals. Tools 1.7.4 parses the modules and then
throws `NoClassDefFoundError: tlc2/value/impl/KSubsetValue`. A diagnostic run
that mechanically retained only the exact TLA module entries from the same jar
could parse and begin state exploration. That is useful evidence for a future
general dependency adapter, but it is not an unchanged dependency run. This
audit therefore rejects the source instead of silently repacking it.

### Direct evaluated-model contamination

The [KesselDB replication history](https://github.com/hassard0/KesselDB/commit/2e638bac5fd4481bf19b231e392e18ae875b460b)
explicitly says `Co-Authored-By: Claude Opus 4.7 (1M context)`. The
[Quickwit TLA introduction commit](https://github.com/quickwit-oss/quickwit/commit/a92e7447508663a58e80b3efac133bfbe9fe513d)
repeatedly credits Claude Opus 4.6. Both are direct contamination and were
rejected before runtime.

## Reproducibility

Runtime checks used TLC 2.19 from `tools/tla2tools.jar`, SHA-256
`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`,
inside the pinned Eclipse Temurin Java 21 image. Containers had no network.
Checkouts were mounted read-only. The exact commit pins, file hashes,
properties, and runtime evidence are in
[`registry/github-audit-fresh-storage-v3.yaml`](../../registry/github-audit-fresh-storage-v3.yaml).
