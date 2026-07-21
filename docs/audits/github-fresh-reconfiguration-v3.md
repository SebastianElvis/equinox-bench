# Fresh GitHub audit: reconfiguration and coordination v3

Date: 2026-07-22

## Result

This pass found four exact-ready task surfaces from two fresh repositories.
They represent three independent lineages because the two Scalecube models are
the static and dynamic surfaces of one lease-election family.

| Repository | Task | Exact TLC run |
|---|---|---:|
| [Scalecube Prism](https://github.com/scalecube/scalecube-prism/tree/8c78f56f1bae7b6876be7b8eb2d180306518ded9/prism-docs/spec) | Leader-driven self-electing quorum | 614,330 distinct states, 156 seconds |
| [Scalecube Prism](https://github.com/scalecube/scalecube-prism/tree/8c78f56f1bae7b6876be7b8eb2d180306518ded9/prism-docs/spec) | Static lease election | 12,333 distinct states, 4 seconds |
| [TLA+ by Example](https://github.com/pduarte21/tla-plus-by-example/tree/e95ed0ca7925fd307a3b7dc3475519e5190d0ec6/models/03-distributed-systems/vector-clocks) | Vector clocks | 563,212 distinct states, 8 seconds |
| [TLA+ by Example](https://github.com/pduarte21/tla-plus-by-example/tree/e95ed0ca7925fd307a3b7dc3475519e5190d0ec6/models/03-distributed-systems/gossip-protocol) | Refined fair-channel gossip | 10,108 distinct states, 1 second |

All four have a reusable license, exact committed root, exact finite config,
complete dependencies, useful configured properties, operational prose, and no
evaluated-model marker in the source history. No benchmark transition,
invariant, dependency, constant, or finite scope was added or repaired.

The search completed seven GitHub code queries before rate limiting. Those
queries returned 655 code hits across 249 repositories. After removing 136
repositories already named by earlier GitHub audits or the scored slate, 215
fresh repositories remained in the raw results. We deeply checked the 20
strongest repositories.

## Admitted sources

### Leader-driven self-electing quorum

This model adds membership change to an expiring-lease leader election
protocol. A configuration may change by one member. Only a leader certified by
the current configuration can make the change, and it must carry its current
fencing epoch into a majority of the new configuration.

This is useful because the safety argument has two separate parts. Majority
overlap prevents two simultaneous leaders. Carrying the high-water fencing
epoch prevents an old lower-epoch lease from becoming valid again after a
configuration shrinks. The source includes two negative configs: one removes
leader-driven transfer and one allows wider membership changes.

The unchanged safe config checks `AtMostOneLeader` and `NoTokenRegression` over
614,330 distinct states. It completes inside the 600-second gate, although its
156-second runtime is above the preferred 120-second target.

### Static lease election

The static base model has acceptors, candidate owners, expiring leases,
promised epochs, acquire or renew actions, and explicit expiration. Its config
checks that at most one owner is certified and that each epoch has one owner.

This is a compact election task with nontrivial time abstraction. It is linked
to the dynamic task above. If both are selected, the benchmark registry should
count one as a semantic variant, not a second independent lineage.

### Vector clocks

The vector-clock model has local events, directed sends, delayed or reordered
messages, pointwise maximum on receive, and a local increment after merging.
The finite config bounds clocks and the in-flight network. It checks that clock
knowledge never decreases.

This task is useful because it tests causal metadata rather than consensus. An
agent must distinguish partial order and concurrency from a single global
clock.

### Refined fair-channel gossip

Each node stores a growing knowledge set. The refined model uses one explicit
channel for every directed process pair and applies fairness to structured send
and receive actions. The temporal property requires every node to learn all
data.

The source also explains why its earlier global-message-pool model does not
give the same convergence guarantee. This gives useful source-backed prose
about the role of topology and fairness.

## Important rejections

The best production sources often failed one exact-source gate:

| Repository | Candidate | Rejection |
|---|---|---|
| [Neon](https://github.com/neondatabase/neon/tree/8f60b04da47ffefe0e52bda2440134b42874eb75/safekeeper/spec) | Safekeeper membership change | The exact config uses `ALIAS`, which the pinned tool rejects. |
| [Oxide Omicron](https://github.com/oxidecomputer/omicron/tree/a3012e0080d7aca311e2dfe2f45cba7ae828ca5b/trust-quorum/tla) | Trust-quorum reconfiguration | The exact root imports `TLCExt`, which is not committed in the repository. |
| [Logless reconfiguration](https://github.com/will62794/logless-reconfig/tree/05178a700a05e3a3e7f1808c39a5f61f2e6cece0) | Dynamic Raft | The exact config uses unsupported `ALIAS`; the repository also lacks a license. |
| [Apache ZooKeeper](https://github.com/apache/zookeeper/tree/53a78e36f99602162643303ab330377fc383b41f/zookeeper-specifications) | Fast leader election | No finite TLC config is committed. |
| [Hermes](https://github.com/ease-lab/Hermes/tree/949229c238818509aed1435c46f9a76819ce2818/tla) | Membership and replication | No TLC config is committed. |
| [Tier IV leader election](https://github.com/tier4/leader_election/tree/480476d2ac8fe707eae4eb32622b88e633356c6a/specification/TLA%2B) | ROS 2 election | The config names no invariant and has an empty `PROPERTIES` section. |
| [Chandy-Lamport exercise](https://github.com/kevburnsjr/tla-plus/tree/acbd0530813498cb366f8a86b41c9929f7e49bf2/distributed-algorithms/3.1%20Chandy-Lamport) | Distributed snapshot | The exact run passes, but the repository does not license this path. |
| [Chatmail models](https://github.com/chatmail/models/tree/f1ad76e6a2696cfb22c164f8131551bc26e08d97/group-membership) | Delta Chat membership | The exact run exceeded 600 seconds, and TLC warns about liveness under its constraints. |
| [Chronicle](https://github.com/adityavkk/chronicle) | Membership | Active Claude-agent instructions fail the authorship gate. |
| [ThrottleKit](https://github.com/AmeyaBorkar/throttlekit) | Heartbeat leasing | Exact run passes, but history records Claude Code session state. |
| [MQDB](https://github.com/LabOverWire/MQDB) | Quorum reconfiguration | Exact run passes, but history explicitly refers to ignored `CLAUDE.md`. |

We did not remove `ALIAS`, copy `TLCExt` from another repository, add properties
to Tier IV, create configs for ZooKeeper or Hermes, or infer a license for the
snapshot exercise. Those changes would violate the unchanged-source policy.

Exact paths, hashes, constants, dependencies, authorship checks, state counts,
and the full rejection list are in
[`registry/github-audit-fresh-reconfiguration-v3.yaml`](../../registry/github-audit-fresh-reconfiguration-v3.yaml).
