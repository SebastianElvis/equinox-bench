# Exact 150-Task Breadth Slate

[`registry/scored-slate.yaml`](../registry/scored-slate.yaml) is the
machine-readable selection of 150 scored breadth packages. It is generated
from 163 Git-tracked `breadth-task.yaml` manifests. It excludes three
scheduling reserves:

- `resource-allocator-refinement`
- `scheduling-resource-allocator`
- `simple-resource-allocator`

It also keeps ten source-ineligible packages only as audit history and
replaces each one with a ready upstream task:

| Retired package | Scored replacement |
|---|---|
| `abstract-thread-barrier` | `julia-scheduler-wakeup` |
| `nonblocking-atomic-commit-state-model` | `nbacg-failure-sensitive-atomic-commit` |
| `zookeeper-system-3-7` | `sdp-zero-trust-access-protocol` |
| `zookeeper-zab` | `cf1s-one-step-crash-consensus` |
| `cometbft-light-client-accountability` | `evolv-bft-byzantine-core` |
| `cometbft-light-client-attacks` | `wasp-asynchronous-verifiable-secret-sharing` |
| `cometbft-light-client-detection` | `wasp-bracha-reliable-broadcast` |
| `ccf-consistency-generic` | `one-shot-primary-backup-replication` |
| `btree-key-value-store-core` | `fortress-rollback-input-queue` |
| `distributed-spanning-tree` | `tcp-connection-establishment` |

Each replacement keeps the same domain and category quota. The old packages
are not deleted because their source audits explain why they were rejected.

The resulting allocation is 90 distributed and 60 concurrent tasks and
matches every predeclared category quota. Six weak-memory packages have
`provisional_license: true`; they remain private-calibration-only until their
redistribution status is resolved.

This registry freezes breadth and early-calibration selection only. A task's
presence does not mean that its oracle, observable contract, hidden traces,
mutants, liveness cases, or robustness configurations are ready. It is not an
official semantic-admission registry.

## Deterministic generation

Run:

```text
uv run python scripts/build_scored_slate.py
uv run python scripts/build_scored_slate.py --check
```

The builder uses `git ls-files`, so unrelated untracked packages in a dirty
working tree cannot silently enter the slate. Records are sorted by `task_id`.
Tests compare the checked-in YAML byte-for-byte with regenerated output and
also assert the reserve set, quotas, domains, provisional-license count, and
hard-pilot invariants.

## Hard-pilot shortlist

The same registry records a 24-task deterministic early-calibration shortlist.
It always includes the three VSR artifacts, the eight tasks with the largest
imported primary TLA+ source footprint, and the eight tasks with the largest
structured-prompt complexity score. Remaining positions use the sum of the
two ordinal ranks, with `task_id` as the final tie-breaker.

`source_tla_loc` is the physical line count across the imported primary root
and dependency modules. Prompt complexity is:

```text
word count + 12 × list-item count + 8 × heading count
```

These are transparent scheduling proxies for choosing an early stress sample.
They do not establish semantic richness, correctness, contamination
resistance, or empirical difficulty. In particular, source LOC is not a claim
that a task is hard; only agent evaluation and semantic-gate diagnostics can
provide difficulty evidence.
