# Upstream property audit

## Purpose

This audit checks whether every selected task has a meaningful correctness
property supplied and enabled by its upstream project. It prevents a runnable
model with only type checking from being treated as a ready benchmark oracle.

The audit covers the exact 150-task scored slate at Git `HEAD`.

## Formal rule

For task (t), let (C_t) be its imported upstream TLC configs and let
(E_t) be the invariant and temporal-property operators enabled by those
configs. Let (T(p)) mean that operator (p) checks only state typing or
shape.

A task passes this screen only if

\[
\operatorname{PropertyReady}(t) =
(C_t \neq \varnothing) \land
(\exists p \in E_t : \neg T(p)).
\]

`SPECIFICATION`, deadlock checking, and a type-only operator do not satisfy the
rule. Unsupported config syntax fails closed. This is a necessary condition,
not a complete admission decision: runtime, license, documentation, lineage,
and semantic-quality checks still apply.

## Method

[`build_upstream_property_audit.py`](../scripts/build_upstream_property_audit.py)
reads the committed scored slate, manifests, and imported configs directly
from Git. It records config hashes and extracts `INVARIANT(S)` and
`PROPERTY/PROPERTIES` directive blocks. Common type-only names, including
prefixed forms such as `PCTypeOK`, are excluded.

Two independent audits reviewed the distributed and concurrent halves. Their
150 task classifications agree exactly with the generated combined audit.

Evidence:

- [`upstream-property-audit-v1.yaml`](../registry/upstream-property-audit-v1.yaml)
- [`upstream-property-audit-distributed-v1.yaml`](../registry/upstream-property-audit-distributed-v1.yaml)
- [`upstream-property-audit-concurrent-v1.yaml`](../registry/upstream-property-audit-concurrent-v1.yaml)

## Results

| Classification | Tasks |
|---|---:|
| Meaningful configured property | 124 |
| Missing imported config | 15 |
| Type-only configured checks | 7 |
| Config present but no property directive | 4 |
| Unresolved config syntax | 0 |
| **Requires replacement or further source evidence** | **26** |

The 26-task gap by fixed category is:

| Category | Gaps |
|---|---:|
| Weak memory | 6 |
| Byzantine agreement and broadcast | 6 |
| Transactions, storage, replication, and consistency | 5 |
| Concurrent data structures | 2 |
| Election, membership, clocks, snapshots, and termination | 2 |
| Reconfiguration, topology, and coordination | 2 |
| Consensus and state-machine replication | 1 |
| Scheduling, work stealing, and barriers | 1 |
| Memory reclamation | 1 |

### Missing imported configs

- Weak memory: `alpha-memory-barrier`, `alpha-memory-full`,
  `alpha-memory-llsc`, `alpha-memory-llsc-barrier`,
  `alpha-memory-load-store`, and `wildfire-cache-coherence`.
- Byzantine: `cometbft-light-client-accountability`,
  `cometbft-light-client-attacks`, `cometbft-light-client-detection`,
  `cometbft-light-client-verification`, and
  `cometbft-proposer-based-timestamp`.
- Election and membership: `cometbft-light-client-supervisor` and
  `zookeeper-fast-leader-election`.
- Reconfiguration: `zookeeper-system-3-7`.
- Consensus: `zookeeper-zab`.

### Type-only configs

- `abstract-thread-barrier`
- `btree-key-value-store-core`
- `crash-fault-folklore-broadcast`
- `distributed-spanning-tree`
- `paxos-commit-protocol`
- `phantom-read-copy-update-memory-safety`
- `two-phase-commit-protocol`

### Configs with no enabled correctness property

- `ccf-consistency-generic`
- `dfinity-ledger-archive`
- `herlihy-wing-prophecy-queue`
- `nonblocking-atomic-commit-state-model`

## Effect on source selection

The previous 16-task replacement estimate was incomplete. The current lower
bound is 26. The five net-new ready lineages from the GitHub audit can fill at
most four of these gaps without changing quotas:

1. Julia scheduler wakeup for scheduling;
2. cf1s for consensus;
3. nbacg for transactions or atomic commit;
4. either SDP or TCP for coordination and topology, after category review.

The remaining minimum is 22 replacement tasks after these four imports. The
six weak-memory and six Byzantine gaps remain the largest source problem.
