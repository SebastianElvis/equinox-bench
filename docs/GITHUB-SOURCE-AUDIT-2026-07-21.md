# GitHub source audit: 2026-07-21

## Goal

This audit checks whether public TLA+ projects can supply benchmark tasks
without writing missing protocol behavior, finite bounds, or properties.

The candidate pool comes from the repeatable GitHub search in
[`GITHUB-SOURCE-SEARCH.md`](GITHUB-SOURCE-SEARCH.md). Three parallel audit
groups then focused on production distributed systems, research protocols,
and concurrency projects.

## Decision rule

A lineage is ready only when it has all of these items:

1. an explicit redistribution license;
2. a pinned commit;
3. an executable TLA+ or PlusCal root;
4. a committed finite TLC configuration;
5. a meaningful upstream property beyond type checking alone;
6. useful protocol documentation;
7. a complete pinned dependency closure;
8. a successful exhaustive run within 120 seconds.

The full reasons are in
[`SOURCE-ADMISSION.md`](SOURCE-ADMISSION.md). Missing evidence is not repaired
by benchmark authors. An unfinished audit is marked unresolved, not rejected.

## Results

| Audit group | Repositories listed | Ready lineages | Already selected | Net-new ready | Maximum current gaps filled |
|---|---:|---:|---:|---:|---:|
| Production distributed | 12 | 4 | 4 | 0 | 0 |
| Concurrency | 20 | 9 | 8 | 1 | 0 |
| Research protocols | 17 | 4 | 0 | 4 | 2 |
| **Total** | **49** | **17** | **12** | **5** | **2** |

The detailed evidence is stored in:

- [`github-audit-production-distributed-v1.yaml`](../registry/github-audit-production-distributed-v1.yaml)
- [`github-audit-concurrency-v1.yaml`](../registry/github-audit-concurrency-v1.yaml)
- [`github-audit-research-protocols-v1.yaml`](../registry/github-audit-research-protocols-v1.yaml)

“Ready lineage” and “replacement task” are different counts. Twelve ready
lineages are already in the 150-task slate. Julia scheduler wakeup is net-new,
but no current replacement slot is in the scheduler category. Of the four
net-new research lineages, cf1s can fill one consensus slot. SDP or TCP may
fill one coordination/topology slot after category review. The atomic-commit
lineage is ready but does not match a current gap. Therefore this pass can
replace at most two current slots without changing the fixed category quotas.

## New blocker found

The audit found that the selected Phantom RCU package has fast executable
configs, but both upstream configs check only `TypeOk`. This fails the current
meaningful-property rule. The known replacement lower bound therefore rises
from 15 to 16. A full property audit over all 150 selected tasks is still
needed, so 16 is a lower bound rather than a final count.

## Weak-memory search

A targeted GitHub code search for `weak memory`, `TSO`, `store buffer`,
`memory model`, `release acquire`, and `C11` found no new source-ready TLA+
weak-memory task.

- [Specula case studies](https://github.com/specula-org/specula-case-studies)
  are generated artifacts and are excluded as hidden oracles.
- [nim-shm-gset](https://github.com/metacraft-labs/nim-shm-gset) contains a
  shared-memory TLA+ model and config, but its pinned revision has no explicit
  repository license.
- The Julia scheduler model discusses weak-memory risks, but its state machine
  does not supply the benchmark's required weak-memory execution model.

The six weak-memory replacement slots remain open.

## Next actions

1. Import cf1s as the consensus replacement candidate.
2. Review SDP and TCP against the coordination/topology category, then import
   at most one.
3. Continue the unresolved repository audits with short, repository-specific
   passes.
4. Run the meaningful-property check across all 150 selected packages.
5. Search dedicated weak-memory artifact archives and request redistribution
   permission for the Wildfire sources in parallel.
