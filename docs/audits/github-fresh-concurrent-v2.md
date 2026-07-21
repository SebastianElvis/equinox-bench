# Fresh GitHub audit: concurrent sources v2

Date: 2026-07-22

## Result

This search found six new source-ready tasks from four repositories.

| Repository | Task | Category | Exact run |
|---|---|---|---:|
| [Gerold103/serverbox](https://github.com/Gerold103/serverbox/tree/1845eb09c528f131e25b7c250ef5d390a2078701/tla) | Blocked MCSP queue | Concurrent data structures | 16,228 distinct states, 2 seconds |
| [Gerold103/serverbox](https://github.com/Gerold103/serverbox/tree/1845eb09c528f131e25b7c250ef5d390a2078701/tla) | Role-switching task scheduler | Scheduling | 334,877 distinct states, 15 seconds |
| [plasma-umass/scalene](https://github.com/plasma-umass/scalene/tree/c2e9e17b2ae499cdcdf549a0f12862d8307634f5/formal) | Signal-queue lock topology | Locks | 72 distinct states, below 1 second |
| [plasma-umass/scalene](https://github.com/plasma-umass/scalene/tree/c2e9e17b2ae499cdcdf549a0f12862d8307634f5/formal) | Signal-safe dictionary snapshot | Concurrent data structures | 99 distinct states, below 1 second |
| [unodb-dev/unodb](https://github.com/unodb-dev/unodb/tree/7f2e05b3a1d14b9fd2742a92b86778c1a5bf04f8/spec/tla) | OLC upsert-erase CAS | Concurrent data structures | 3,592 distinct states, below 1 second |
| [Entrolution/bengal-stm](https://github.com/Entrolution/bengal-stm/tree/ef6222500e4ffa62a7361aed74cd03bd514e0ce4/specs) | Footprint-aware STM scheduler | Concurrent transactions | 1,900,552 distinct states, 22 seconds |

All six have a reusable license, independent operational documentation, an
exact root, an exact finite config, meaningful configured safety properties,
complete dependencies, a clean exhaustive run, and no evaluated-model marker
in the exact root history.

The search covered 385 raw repository results from ten GitHub code queries. We
removed every repository already named by a GitHub audit and every current
scored source before deep review. This left 364 fresh raw results. Most were
false positives, tutorials, unrelated `.cfg` files, or repositories missing a
required source gate. We deeply audited the eight strongest repositories.

## Admitted sources

### Serverbox blocked MCSP queue

The model describes a semi-lock-free queue made from a list of bounded blocks.
One producer writes to the newest block and publishes batches. Multiple
consumers read from the oldest block without a lock and use a lock only when
switching blocks. The source comments explain the operational visibility
points, flush sequence, block allocation, consumer movement, and rare lock
path. The production scheduler documentation explains the same blocked queue
architecture.

The config checks block indexes, queue size, garbage visibility, and binary lock
ownership. It also checks eventual complete delivery. TLC completes quickly.
TLC warns that the config combines symmetry with liveness, so the safety result
is authoritative but the temporal result is diagnostic only.

### Serverbox task scheduler

This is a multi-threaded scheduler with front, scheduler, and worker roles. Any
worker may temporarily own the single scheduler role. It supports deadlines,
wakeups, atomic signals, front and ready queues, and task reposting. The module
contains a detailed bad interleaving that explains why wakeup plus flag setting
must be atomic.

The exact config checks that a task is never present in two executable places
and that all tasks, signals, and queues eventually finish. TLC exhausts 334,877
states. As with MCSPQueue, symmetry makes the liveness verdict diagnostic; the
single-place safety result remains valid.

Serverbox also has an interruptible-mutex model. Its exact run is clean, but its
only configured invariant is `TotalInvariant`, which the source defines as
`TRUE`. Deadlock checking alone does not satisfy our explicit meaningful
property gate, so it is not admitted.

### Scalene lock topology

The model maps directly to the three production signal-queue workers, their
individual locks, a main output thread that acquires all locks in one order,
and a signal handler that performs lock-free queue insertion. It checks mutual
exclusion, that the handler is never blocked by lock state, output progress,
and deadlock freedom. The formal README gives exact implementation mappings and
assumptions.

### Scalene signal-safe snapshot

This model captures a signal handler inserting into a dictionary while the main
thread iterates it. The admitted config iterates a snapshot and checks that it
never faults, contains only entry-time keys, and completes over all entry-time
keys. The paired upstream bug config uses live iteration and violates
`NoIterationFault`. This gives a useful upstream distinguishing mutant.
The unchanged negative config reproduced the expected five-state fault trace.

Both Scalene TLA+ roots were introduced by Emery Berger in one commit. The exact
commit does not name Claude, Codex, Copilot, or another evaluated model.

### UNOdb OLC upsert-erase

UNOdb ships twelve stages for optimistic lock coupling in an adaptive radix
tree. We count only one lineage. The chosen stage models an upserter that reads
a value, releases optimistic read state, re-traverses, validates the version,
and erases only if the observed value is still current. A concurrent writer may
update, remove, or reinsert the key.

The exact config checks CAS safety, writer mutual exclusion, version
consistency, and no erase of an empty slot. The state-constraint warning means
the configured progress claim remains diagnostic. The safety properties pass
over 3,592 distinct states.

### Bengal STM scheduler

This is the largest admitted source in this pass. It models a transaction
scheduler that uses declared read/write footprints, versions, incarnations,
admission gates, retry tracking, dependency cascades, and bounded fibers. Its
documentation maps every invariant to implementation behavior, explains the
bugs that motivated the protocol, includes negative controls, and records exact
state counts.

The unchanged finite config checks nine meaningful invariants and deadlock
freedom. It exhausts 1,900,552 distinct states in 22 seconds. The exact root
history has twelve commits by Greg von Nessi and no evaluated-model marker.

## Rejected repositories

| Repository | Candidate | Reason |
|---|---|---|
| [lessrest/xtc](https://github.com/lessrest/xtc/tree/2800549d72335739468ee9da16827ae6fb2e8de3/spec) | TaskScope and channel waiters | The unchanged roots fail lexical analysis on unsupported Unicode notation |
| [fission/fission](https://github.com/fission/fission/tree/2062dc421c3ecc39f8c5a1164b49deaa573e0068/docs/rfc/specs) | Durable queue lease protocol | Both exact TLA+ commits name Claude Opus 4.8 as co-author |
| [arnaudbos/boring-task-queue](https://github.com/arnaudbos/boring-task-queue/tree/73e78d20241f71ba6eac14aca8991d5c17db395e) | PostgreSQL task queue | No license file |
| [ThomWright/congestion-limiter](https://github.com/ThomWright/congestion-limiter/tree/82016421d52f0c65d09beb5f7827f782920eff47/spec) | Multi-pool semaphore | The TLA+ roots are generated from Quint and are not committed |

We did not translate Quint, replace Unicode symbols, add a property to the
interruptible mutex, or change any config. Those actions would create or repair
source material and violate the unchanged-source rule.

## Remaining gaps

This pass improves concurrent data structures, scheduling, locks, and
transactional concurrency. It found no ready memory-reclamation, persistent or
recoverable concurrency, or weak-memory task. Those categories still need
separate upstream-source searches.

Exact paths, hashes, constants, properties, dependencies, run results,
authorship evidence, and rejection codes are in
[`registry/github-audit-fresh-concurrent-v2.yaml`](../../registry/github-audit-fresh-concurrent-v2.yaml).
