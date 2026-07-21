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

Two independent audits reviewed the earlier distributed and concurrent halves.
Their classifications agree with all 146 unchanged tasks in the current
generated audit. The four replacements were separately checked by their import
agents and exhaustive TLC runs.

Evidence:

- [`upstream-property-audit-v1.yaml`](../registry/upstream-property-audit-v1.yaml)
- [`upstream-property-audit-distributed-v1.yaml`](../registry/upstream-property-audit-distributed-v1.yaml)
- [`upstream-property-audit-concurrent-v1.yaml`](../registry/upstream-property-audit-concurrent-v1.yaml)

## Results

| Classification | Tasks |
|---|---:|
| Meaningful configured property | 128 |
| Missing imported config | 13 |
| Type-only configured checks | 6 |
| Config present but no property directive | 3 |
| Unresolved config syntax | 0 |
| **Requires replacement or further source evidence** | **22** |

The 22-task gap by fixed category is:

| Category | Gaps |
|---|---:|
| Weak memory | 6 |
| Byzantine agreement and broadcast | 6 |
| Transactions, storage, replication, and consistency | 4 |
| Concurrent data structures | 2 |
| Election, membership, clocks, snapshots, and termination | 2 |
| Reconfiguration, topology, and coordination | 1 |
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

### Type-only configs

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

## Effect on source selection

The previous 16-task replacement estimate was incomplete. The corrected audit
found 26 slots. Four are now replaced without changing quotas:

1. Julia scheduler wakeup for scheduling;
2. cf1s for consensus;
3. nbacg for transactions or atomic commit;
4. either SDP or TCP for coordination and topology, after category review.

The current minimum is 22 replacement tasks after these four imports. The
six weak-memory and six Byzantine gaps remain the largest source problem.
