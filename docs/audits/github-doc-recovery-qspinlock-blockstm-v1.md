# Documentation recovery: qspinlock and Block-STM

Date: 2026-07-22

## Result

The qspinlock task is now source-ready and imported. The Block-STM `Tx` and
`Executor` documentation gates still fail.

| Candidate | Documentation result | Reason |
|---|---|---|
| [Linux qspinlock model](https://github.com/rs3lab/kernel-tla/tree/c8aff149b069ec39e1f676166bcd6285b222c227) | Source-ready | Authoritative prose covers every modeled path, and the unchanged config finishes cleanly |
| [Block-STM Tx](https://github.com/yihuang/blockstm-spec/blob/7c52557d8480a3587c3cee6dbdacf92fd0be5c56/Tx.tla) | Reject | The paper describes a different abort, dependency, and commit protocol |
| [Block-STM Executor](https://github.com/yihuang/blockstm-spec/blob/7c52557d8480a3587c3cee6dbdacf92fd0be5c56/Executor.tla) | Reject | It inherits the Tx differences and adds model-only validation-wave and commit behavior |

The source-ready verdict is not an official benchmark correctness result.
qspinlock still needs bidirectional semantic calibration before it can enter a
scored slate.

## qspinlock runtime result

The exact `qspinlock.tla` and `qspinlock.cfg` files from commit
`c8aff149b069ec39e1f676166bcd6285b222c227` completed without error:

| Field | Result |
|---|---:|
| TLA+ Tools | 1.7.4, TLC2 2.19 rev 5a47802 |
| Container | `tla-agent-bench@sha256:d1725714d63d742b3ee753b09c3259f0a28024a6d22c8fbd9803c198aba2582a` |
| Isolation | No network, read-only container, 8 CPUs, 16 GB memory limit |
| Deadlock checking | Enabled |
| Wall time | 84 seconds |
| Generated states | 17,448,913 |
| Distinct states | 6,026,907 |
| Search depth | 258 |
| States left | 0 |
| Verdict | No error |

No source, config, constant, property, or checker behavior was changed. The
separate package smoke run enabled action coverage and also passed. It observed
every generated control action, including the pending path, queue path, queue
head, successor handover, critical section, and unlock. That diagnostic took
224.1 seconds and is diagnostic only.

## qspinlock: documentation recovered

The model was written by Catalin Marinas from the Linux qspinlock
implementation. Its two path-specific commit notes say that it uses Will
Deacon's forward-progress changes and bounds the pending-to-locked wait.

The matching upstream Linux patch series was merged in April 2018. The
official source at commit
[`81d3dc9`](https://github.com/torvalds/linux/blob/81d3dc9a349b1e61d77106bbb05a6e6dd29b9d5e/kernel/locking/qspinlock.c)
contains a state-transition diagram and operational comments for:

- the 32-bit lock word, with locked, pending, and encoded queue-tail fields;
- the uncontended fast path and try-lock path;
- bounded waiting during a pending-to-locked handover;
- setting and undoing the pending bit;
- allocating one MCS node per CPU and nesting level;
- exchanging the tail, linking to a predecessor, and waiting locally;
- queue-head acquisition, optional tail clearing, and successor wake-up; and
- releasing the lock by clearing the locked byte.

The generic
[`qspinlock.h`](https://github.com/torvalds/linux/blob/81d3dc9a349b1e61d77106bbb05a6e6dd29b9d5e/include/asm-generic/qspinlock.h)
documents fast acquisition, try-lock, and unlock. The
[`qspinlock_types.h`](https://github.com/torvalds/linux/blob/81d3dc9a349b1e61d77106bbb05a6e6dd29b9d5e/include/asm-generic/qspinlock_types.h)
comments document the packed fields.

Three immutable Linux change notes bind the model's special forward-progress
variant:

- [`6512276`](https://github.com/torvalds/linux/commit/6512276d97b160d90b53285bd06f7f201459a7e3) explains why pending handover spinning must be bounded.
- [`59fb586`](https://github.com/torvalds/linux/commit/59fb586b4a07b4e1a0ee577140ab4842ba451acd) replaces the unbounded slow-path compare-and-exchange loop with the pending-bit operation used by the model.
- [`c61da58`](https://github.com/torvalds/linux/commit/c61da58d8a9ba9238250a548f00826eaf44af0f7) removes the queue-head compare-and-exchange retry loop.

The model intentionally covers the native, non-paravirtual algorithm. It treats
the relevant atomic operations as atomic TLA+ steps and does not model
architecture-specific barriers. Its CPU count, nesting-level count, and pending
loop bound are finite config parameters. These are clear abstraction boundaries;
we do not need to add a missing transition.

Together, the official Linux comments and exact patch notes are enough to write
a standalone NL prompt without translating the TLA+ control flow into prose.

The imported package is
[`breadth-tasks/linux-qspinlock`](../../breadth-tasks/linux-qspinlock). It
contains byte-identical source, config, license, and repository documentation;
a structured NL prompt; a projected semantic contract; a checked observable
API; task rationale and references; and package-level smoke evidence.

## Block-STM: the paper does not match the pinned variant

The primary [Block-STM paper, arXiv v2](https://arxiv.org/pdf/2203.06871v2)
is detailed and authoritative. It covers preset transaction order,
multi-version reads, read and write sets, validation, incarnations, abort and
re-execution, execution and validation counters, task scheduling, dependency
waiting, and sequential-equivalent final state.

That is not enough for these exact TLA+ roots. The differences are semantic,
not only naming or implementation detail.

| Behavior | Paper | Pinned `Tx`/`Executor` |
|---|---|---|
| Aborted writes | Convert the last write set to estimate markers | Clear the transaction's overlay |
| Dependency read | Wait for the lower transaction and resume later | No estimate marker or dependency-wait state |
| Commit | Detect whole-block completion; the paper defines a theoretical global commit point | Explicit `TryCommit` action advances `commit_idx` one transaction at a time |
| Transaction logic | VM returns opaque read and write sets | Synthetic read/write subsets and a model-specific sum-plus-one write function |
| Validation generation | Counter resets and version/status checks | Additional `validation_wave` and `tx_validated_wave` state |
| Executor termination | Double-collect completion logic | Requires both scheduler indices, no active task, and the model's rolling commit index |

An author commit note explicitly says the model avoids estimate markers “so
far,” but it does not document the replacement abort protocol. Another author
note documents broader multi-key access patterns but not the synthetic write
function. The paper cannot supply these missing choices because its own
algorithm does something different.

Writing an exact prompt would therefore require a curator to recover the clear,
commit, validation-wave, and synthetic transaction behavior from the TLA+ code.
That fails the standalone prompt rule. `Executor` also extends `Tx`, so a strong
scheduler-level match cannot repair the inherited mismatch.

The full path hashes, document hashes, behavior mapping, and rejection codes are
in
[`registry/github-audit-doc-recovery-qspinlock-blockstm-v1.yaml`](../../registry/github-audit-doc-recovery-qspinlock-blockstm-v1.yaml).
