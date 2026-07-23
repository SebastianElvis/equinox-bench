# Declared-surface automatic gold probe: next ten eligible roots (v5)

Date: 2026-07-21

## Scope

V5 excludes the exact union of all 40 task IDs frozen in the v1 through v4
reports. The runner records the four predecessor paths and SHA-256 hashes in
chronological order. It then applies the unchanged source, header-only rename,
declared-surface, `Init`/`Next`, and imported-config eligibility checks and
sorts by source byte count and task ID.

Every candidate is the exact imported root with only its outer module name
changed to `Solution`. The batch ran sequentially in
`tla-agent-bench:semantic-current`, with Docker networking disabled, 8 CPUs,
16 GB memory, and 60 seconds per semantic direction. The evaluator uses the
pinned TLA+ Tools 1.7.4 JAR.

## Results

V5 produced four bidirectional passes, two bidirectional timeouts, four
pre-wrapper infrastructure rejections, and no semantic mismatches. State
columns are generated / distinct / depth / TLC seconds.

| Rank | Task | Domain | Class | Oracle → candidate | Candidate → oracle |
|---:|---|---|---|---|---|
| 1 | `cartesi-optimistic-batch-recovery` | distributed | timeout | — / — / — / 60.015 | — / — / — / 60.018 |
| 2 | `pingcap-collapse-rollbacks` | distributed | infrastructure | pre-wrapper rejection | pre-wrapper rejection |
| 3 | `azure-engine-reclamation-recovery` | concurrent | pass | 68,978 / 11,425 / 14 / 1.045 | 68,978 / 11,425 / 14 / 1.006 |
| 4 | `kame-thread-epoch-seqlock-reclamation` | concurrent | pass | 5,138,891 / 1,445,052 / 61 / 33.571 | 5,138,891 / 1,445,052 / 61 / 32.963 |
| 5 | `kame-chunk-recycle-microscopic` | concurrent | pass | 12,539 / 3,922 / 19 / 0.862 | 12,539 / 3,922 / 19 / 0.817 |
| 6 | `dfinity-people-parties` | distributed | timeout | — / — / — / 60.015 | — / — / — / 60.062 |
| 7 | `flexible-raft` | distributed | infrastructure | pre-wrapper rejection | pre-wrapper rejection |
| 8 | `pull-raft` | distributed | infrastructure | pre-wrapper rejection | pre-wrapper rejection |
| 9 | `azure-fabric-completion-recovery` | concurrent | pass | 54,688 / 11,625 / 30 / 1.035 | 54,688 / 11,625 / 30 / 1.072 |
| 10 | `ubisoft-task-scheduler` | concurrent | infrastructure | pre-wrapper rejection | pre-wrapper rejection |

The infrastructure cases are imported configurations that assign self-named
finite model values to root-level nullary operators: PingCAP uses
`c1`–`c3`; Flexible Raft uses `n1`–`n5` and `v1`–`v2`; Pull Raft uses
`n1`–`n3` and `v1`; and the Ubisoft scheduler uses two task, user, and worker
identifiers. The automatic probe does not infer those mappings. They may be
retried only through explicit, audited `nullary_operator_overrides`, so these
results are infrastructure limitations rather than semantic failures.

## Limitations

- A pass establishes finite equality of the complete declared state vector
  for one imported scope; it is not an unbounded proof.
- A timeout establishes neither equality nor inequality and has no final
  state count.
- This probe does not assess prompt fidelity, liveness, fairness, mutants,
  robustness, or an agent submission.
- Every record preserves `official_pass: null`.

## Reproduction

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-gold-probe-smallest10-v5.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v2.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v3.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v4.json \
  --probe-version declared-surface-smallest10-v5 \
  --image tla-agent-bench:semantic-current

uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-gold-probe-smallest10-v5.json \
  --check
```
