# Replacement candidates v1

## Result

The local search does not contain 21 ready replacements. It contains no
unselected package with a clean `generous-v1` report. Existing source audits
add two public, distinct, runtime-verified lineages and one private
non-commercial reserve. They can cover at most 3 of 21 slots without reuse.
Eighteen slots still need GitHub search.

This is a candidate registry, not a slate change. It adds no protocol behavior,
configuration, invariant, or finite scope.

## Best candidates

| Candidate | Best slot | Evidence | Remaining work |
|---|---|---|---|
| `turso-sqlite-wal-transactions` | `dfinity-ckbtc` | [Pinned Turso source](https://github.com/tursodatabase/turso/tree/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx); MIT; exact config; four properties; pinned run passed in 29 seconds | Import, package prompt, run generous smoke. This changes the slot from distributed storage to concurrent transactions. |
| `cactus-double-buffer` | `disruptor-mpmc-apalache` | [Pinned cactus-rt source](https://github.com/cactusdynamics/cactus-rt/tree/1ac871c818d4698684461e9fdbb6555c59cf549b/tla/double_buffer/original); MPL-2.0; exact config; three assertions; pinned run passed in 1 second | Import, package prompt, run generous smoke. |
| `viri-hotstuff2-byzantine` | `ccf-raft-model-checking` | [Pinned Viri source](https://github.com/RockyOmvi/Viri/tree/b270c7b57aa3cf7a316a6ac1d11ba82e79c53fb8/docs/tla); exact Byzantine config; safety; pinned run passed in 2 seconds | Private non-commercial use only under BUSL-1.1; import, smoke, and review HotStuff lineage independence. |

A fresh gap search also found
[`oxia-replication`](https://github.com/oxia-db/oxia/tree/9011f11ffee385e6133b43e72ab5f3796768689e/tlaplus).
It has Apache-2.0 licensing, an exact config, embedded operational
documentation, and four configured invariants. It is not ready yet: the module
warns that nontrivial exhaustive scopes are large, and no pinned runtime or
full contamination audit has been run. It is now a provisional alternative for
the open consensus slots.

The detailed hashes, properties, runtime evidence, and source links are already
stored in `registry/github-audit-storage-reclamation-final-v1.yaml` and
`registry/github-audit-byzantine-weak-memory-v1.yaml`.

## Slot allocation and gaps

| Replace task | Category | Candidate | Status or gap |
|---|---|---|---|
| `ccf-raft-model-checking` | consensus/SMR | `viri-hotstuff2-byzantine` | Private-only candidate; category changes to Byzantine agreement. |
| `dfinity-ckbtc` | storage/consistency | `turso-sqlite-wal-transactions` | Public candidate; domain changes to concurrent. |
| `dfinity-subnet-splitting-v1` | reconfiguration/topology | — | Exact dependency now imports, but every upstream config omits `INIT_ROUTING_TABLE`. |
| `dfinity-subnet-splitting-v2` | reconfiguration/topology | — | Exact dependency now imports, but every upstream config omits `SUBNET_ID_LIST`. |
| `dijkstra-scholten-termination-checker` | election/termination | — | ZooKeeper FLE has no exact upstream finite config. |
| `disruptor-mpmc-apalache` | concurrent data structures | `cactus-double-buffer` | Public candidate. |
| `disruptor-spmc-apalache` | concurrent data structures | — | Barrier alternative duplicates a selected lineage; B-tree and prophecy queue lack meaningful configured properties. |
| `etcd-raft-model-checking` | consensus/SMR | — | Byzantine Paxos vote proof duplicates a selected lineage; ZooKeeper Zab has no config. |
| `ewd426-self-stabilizing-token-ring` | reconfiguration/topology | — | ArmoniK fails pinned 1.7.4; ZooKeeper has no config. |
| `ewd840-json-trace-export` | election/termination | — | No distinct ready local lineage. |
| `kafka-consumer-group-kip-848` | election/membership | — | ZooKeeper FLE has no config. |
| `kafka-replication-kraft-v3-5` | storage/consistency | — | CCF single-node duplicates selected CCF consistency and lacks generous smoke; Dfinity Ledger has no configured property. |
| `kame-chunk-allocation` | memory reclamation | — | CSP stack-pool has AI-coauthor contamination; Phantom RCU checks only TypeOK. |
| `kame-thread-epoch-seqlock-reclamation` | memory reclamation | — | Same gap; no uncontaminated distinct source passes the property rule. |
| `kraft-pull-raft` | consensus/SMR | — | Vote proof duplicates selected Byzantine Paxos. |
| `kraft-with-reconfiguration` | reconfiguration | — | ArmoniK is tool-incompatible; distributed spanning checks only TypeOK. |
| `raft-reconfiguration-add-remove` | reconfiguration | — | No pinned-tool-compatible local source. |
| `spanning-algorithm-checker` | topology | — | Alternative spanning package checks only TypeOK. |
| `vsr-revisited` | consensus/SMR | — | No distinct ready local consensus lineage. |
| `vsr-view-change-assume-new-view-change` | consensus/SMR | — | No distinct ready local consensus lineage. |
| `vsr-view-change-incremental-resend` | consensus/SMR | — | No distinct ready local consensus lineage. |

## Local near-candidates rejected for now

- `ccf-single-node-consistency` has strong configs and twelve invariants, but no
  generous smoke and it duplicates selected CCF consistency.
- `byzantine-paxos-vote-proof` has invariants and refinement, but no generous
  smoke or prompt and it duplicates selected Byzantine Paxos.
- `barriers-refinement-stack` has strong properties, but no generous smoke and
  duplicates the selected barrier lineage.
- `csp-stack-pool-reclamation` has strong reclamation properties, but its
  introducing commit names Claude Sonnet 4.6 as co-author.
- The four ArmoniK reserves have meaningful properties but fail the fixed TLA+
  Tools 1.7.4 path.
- ZooKeeper packages have mature source and licenses but no exact upstream
  finite configurations.
- Several other packages configure only `TypeOK`, or no correctness property.
  They are not replacements.

Existing candidate audits also reject Gemot HotStuff, Navio checkpoint
accountability, Elara BFT seal liveness, and Melissi membership after the
contamination check. They are not available to fill these gaps.

The fresh GitHub pass also found many duplicate Raft/VSR copies, generated or
derived repositories, and a new XRaft model with no repository license. None
was promoted. GitHub rate limiting stopped the final broad reclamation and
linearizability queries; this does not weaken any admission decision because
unverified hits are never counted as ready.

## Next search

Search GitHub for eighteen distinct source-ready lineages, with priority on six
consensus/SMR slots, six reconfiguration/topology slots, three election or
termination slots, one concurrent-data-structure slot, and two
memory-reclamation slots. Category ratios may move, but every imported source
must still satisfy the same license, exact-config, meaningful-property,
contamination, runtime, and lineage checks.

The machine-readable allocation is
[`registry/replacement-candidates-v1.yaml`](../../registry/replacement-candidates-v1.yaml).
