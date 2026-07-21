# GitHub audit: concurrent replacement candidates

Date: 2026-07-22

## Result

This audit checked six proposed repositories and admitted no task. The files
contain several useful models, but none passes every source-admission gate.

| Repository | Candidate | Result | Main reason |
|---|---|---|---|
| [rs3lab/kernel-tla](https://github.com/rs3lab/kernel-tla/tree/c8aff149b069ec39e1f676166bcd6285b222c227) | Linux qspinlock | Reject | The README is not detailed enough for a standalone NL prompt |
| [yihuang/blockstm-spec](https://github.com/yihuang/blockstm-spec/tree/7c52557d8480a3587c3cee6dbdacf92fd0be5c56) | Block-STM Tx, Executor, Dependency | Reject | Protocol prose is too short; Dependency was authored with Copilot |
| [lorin/lsm-tree-tla](https://github.com/lorin/lsm-tree-tla/tree/57f1beb8fb8ea3818cdab2c261d5b5289e3d8465) | Concurrent LSM tree | Reject | One-sentence README and unchanged config failure |
| [QuangTung97/tla-plus](https://github.com/QuangTung97/tla-plus/tree/9fd6dfc76630a4b7e1a5ef66e4aa153051d184ec/JobPool) | Keyed job pool | Reject | No license; empty README |
| [apple-oss-distributions/xnu](https://github.com/apple-oss-distributions/xnu/tree/f6217f891ac0bb64f3d375211650a4c1ff8ca1ea) | XNU rwlock | Reject | No TLA+ file exists in the pinned tree |
| [marcelocantos/csp](https://github.com/marcelocantos/csp/tree/e33af402c033ca7298e1a2b4c306a2c165781579/formal) | Per-worker wake | Reject | Exact oracle files were co-authored by Claude |

No TLC run was started. Our policy permits an exhaustive run only after every
static gate passes. SANY loaded qspinlock and the human-authored Block-STM `Tx`
and `Executor` dependency closures. These are diagnostic parse results, not
runtime verification or correctness results.

## qspinlock

The pinned package has a GPL-2.0 license, an unchanged finite config, a complete
PlusCal translation, and meaningful mutual-exclusion checking. Its config uses
three CPUs, one queue node per CPU, and one bounded pending loop. It checks
`TypeInv` and `ExclInv`; the two progress properties are commented out.

The lineage is useful and different from the existing reader/writer and async
locks. However, the upstream README only identifies the Linux implementation
and says that unbounded compare-and-exchange loops were removed. It does not
explain the fast path, pending path, MCS queue, priority levels, or unlock
behavior. Writing those transitions into a prompt would require us to recover
the algorithm from the TLA+ or Linux code. That is not a ready NL source.

This is the best candidate for re-audit if the exact model can be linked to an
authoritative design document that covers all modeled behavior.

## Block-STM

The MIT repository contains three finite roots:

- `Tx.tla` checks eventual full commit and consistency with sequential commit
  order.
- `Executor.tla` adds multiple executors and checks that two executors never run
  the same transaction concurrently.
- `Dependency.tla` checks push-validation dependencies, acyclicity, abort
  behavior, progress, and equality with sequential execution.

The dependency closures are present: `Tx`, `Executor`, and `Dependency` use
`Mem.tla` and `Store.tla`. SANY loaded the unchanged `Tx` and `Executor` roots.

The README does not describe transaction validation, incarnations,
re-execution, commit order, dependency updates, scheduler actions, or fairness.
It is not enough to write the requested self-contained NL prompt. There is also
a direct authorship problem for `Dependency.tla` and `Dependency.cfg`: two
commits name GitHub Copilot as the author, and an earlier commit names Copilot
Autofix. `Tx` and `Executor` do not show those markers in their path histories,
but they still fail the documentation gate.

## LSM tree

The MIT model has a concrete LSM tree, an abstract key-value store dependency,
and a refinement property. The README contains only one descriptive sentence.
The unchanged `lsmtree.cfg` also uses a one-line `ALIAS` directive that fails
with the pinned evaluator, as recorded in the earlier storage audit. Changing
the config would violate the unchanged-source rule.

## JobPool

JobPool has a finite three-node, three-key config with many queue, uniqueness,
termination, and channel-close properties. The upstream comments report about
18 million generated states for the current model. These are strong property
and scope signals.

The repository has no license file, and `JobPool/README.md` is empty. Public
GitHub access does not allow us to redistribute the oracle, and there is no
independent prose from which to build a prompt. We therefore stopped before
TLC.

## Apple XNU

The full recursive tree at commit
`f6217f891ac0bb64f3d375211650a4c1ff8ca1ea` contains no `.tla` or `.cfg` files.
The only rwlock matches are C mock files under `tests/unit/mocks/fibers`.

An earlier GitHub index listed `xnu/tools/tla/rwlock.cfg` under the separate
`apple-open-source/macos` monorepo mirror. That path is not present in the
requested `apple-oss-distributions/xnu` source, so this repository supplies no
pin-able TLA+ task.

## PerWorkerWake

This Apache-2.0 package has good operational prose, an unchanged two-worker
config, four configured invariants, and a paired buggy model. It is also close
to the scheduler-wakeup lineage already selected from Julia.

The exact correct and buggy TLA+ roots and configs were introduced together in
commit `d80732c0bdb22f4336f23ace535ea6ab3cea1df1`. That commit names Claude Sonnet
4.6 as co-author. Because Claude is an evaluated model family, this is circular
oracle evidence and fails the independent-authorship rule.

## What can be recovered later

Two candidates deserve a future re-audit without weakening any gate:

1. qspinlock, if an authoritative protocol document is bound to the exact
   modeled variant.
2. Block-STM `Tx` and `Executor`, if a paper or design document is shown to
   describe the exact transitions and assumptions in these roots.

We must not fill those missing details by reading the TLA+ structure and writing
our own protocol description. The exact paths, hashes, properties, dependency
closures, authorship evidence, and rejection codes are in
[`registry/github-audit-replacement-concurrent-v1.yaml`](../../registry/github-audit-replacement-concurrent-v1.yaml).
