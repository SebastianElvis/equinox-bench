# Storage and concurrent-data source audit

## Result

This search found **two ready lineages** for the six open slots:

| Category | Ready source | Fresh TLC result |
|---|---|---:|
| Transactions, storage, replication, consistency | [One-shot primary-backup replication](https://github.com/danwt/demo-primary-backup-replication/tree/6859293ce7c1fcd2df0960323ac0cf3a86f96e1c) | 28,455 distinct states, depth 26, about 1 second |
| Concurrent data structures | [Fortress Rollback input queue](https://github.com/wallstop/fortress-rollback/tree/224f325bb22405c59c4826d1fb276d77b39d5429/specs/tla) | 56,540 distinct states, depth 11, about 2 seconds |

The search did not find enough strict replacements for all six slots. Three
storage slots and one concurrent-data-structure slot remain open. We should
not weaken the source rules to fill them.

The full machine-readable evidence is in
`registry/github-audit-storage-data-v1.yaml`.

## Why the two sources are ready

Both sources have all required parts at one pinned revision:

- an executable TLA+ root;
- an upstream finite TLC config;
- a meaningful upstream property;
- a clear redistribution license;
- enough protocol and implementation prose for a standalone prompt;
- a fresh exhaustive TLC run below 120 seconds.

The primary-backup task adds a small crash-stop replication protocol. The
input-queue task adds a production circular buffer with prediction,
confirmation, discard, frame delay, and peer-freeze behavior. These are
independent of the lineages already used for the two broken slots.

## Important rejected sources

- CockroachDB Parallel Commits is a strong source, but its exact upstream
  liveness config did not finish within 120 seconds.
- PGo's concurrent queue has meaningful safety and liveness checks, but its
  exact config also exceeded 120 seconds. TLC also warns about its use of
  symmetry and a constraint during liveness checking.
- ScalarDB has excellent protocol prose. Its committed Toolbox wrappers and
  configs do not load correctly with the pinned tools.
- The MongoDB VLDB 2025 transaction artifact and conflict-free snapshot
  isolation artifact have good models but no explicit repository license.
- PageQueue, the course stack, and the small MSQueue model check only types or
  no property. They cannot provide a behavioral oracle.
- Several other queue, cache, snapshot, and chain-replication repositories
  have no license, no finite config, or both.

These are strict rejections under `docs/SOURCE-ADMISSION.md`. They do not mean
the research or implementation is poor. They only mean the source is not
ready for this benchmark without us adding semantics, bounds, or legal terms.

## Next action

Import the two ready sources with exact upstream bytes. Keep their original
configs and property declarations. Then continue the search for three storage
lineages and one concurrent-data-structure lineage. Do not repair rejected
models inside the benchmark.
