# Exact 150-Task Breadth Slate

[`registry/scored-slate.yaml`](../registry/scored-slate.yaml) is the
machine-readable selection of 150 scored breadth packages. It is generated
from 201 Git-tracked `breadth-task.yaml` manifests. It excludes four reserves
and 47 retired packages. The reserve set is:

- `armonik-object-processing-1`
- `armonik-object-processing-2`
- `armonik-object-processing-3`
- `armonik-session-processing-1`

The full replacement map is stored in the generated registry. The latest five
source-defect replacements are:

| Retired package | Scored replacement |
|---|---|
| `ewd426-self-stabilizing-token-ring` | `cactus-double-buffer` |
| `spanning-algorithm-checker` | `tlaplus-nano-blockchain-small` |
| `vsr-revisited` | `byzantine-paxos-vote-proof` |
| `vsr-view-change-assume-new-view-change` | `ccf-single-node-consistency` |
| `vsr-view-change-incremental-resend` | `turso-sqlite-wal-transactions` |

The old packages are not deleted because their source audits explain why they
were rejected.

The resulting allocation is 86 distributed and 64 concurrent tasks. It is a
documented readiness-first deviation from the initial 90/60 target. The exact
category counts and deviations are stored in the registry. No selected task
has a provisional license.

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
It always includes the five latest source-ready replacements, the eight tasks with the largest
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
