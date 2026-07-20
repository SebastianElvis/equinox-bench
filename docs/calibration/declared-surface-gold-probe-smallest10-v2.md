# Declared-surface automatic gold probe: next ten eligible roots (v2)

Date: 2026-07-21

## Frozen selection

Batch v2 applies the same source-only eligibility policy as v1, but excludes
every task recorded in the committed v1 report before ordering candidates.
This includes all nine v1 semantic passes and the Chameneos infrastructure
case. Tasks with committed or working-tree semantic contracts are also
ineligible.

The runner now supports:

- `--exclude-report`, which freezes an exclusion set from a prior
  machine-readable report before selecting a new batch; and
- `--frozen-input`, which reruns the exact ordered task inputs of an existing
  report without allowing later contract promotions to shift the batch.

Report validation is intrinsically frozen to the report's recorded inputs, so
the committed v1 `--check` remains stable after later promotions.

After the exclusions, the deterministic `(source_bytes, task_id)` order
selected:

1. asynchronous termination abstraction;
2. bounded blocking queue;
3. asynchronous Byzantine agreement;
4. Peterson lock refinement;
5. poison-pill blocking queue;
6. Disruptor SPMC;
7. dining philosophers;
8. resource allocator implementation;
9. Safra asynchronous termination; and
10. BOSCO one-step agreement.

## Execution policy

Every candidate was the exact imported root with only its verified outer
module name changed to `Solution`. Temporary contracts used the scaffolding
audit's complete declared constants and variables. Temporary finite
configurations contained only the first imported config's extracted
`CONSTANT(S)` block.

Runs were sequential in Docker with `--network none`, 8 CPUs, 16 GB memory,
and a 60-second cap for each semantic direction. The run used image
`sha256:fcc212b0d69bb9bf47aa6e11037dff3e47bf8ba546ddd325d0665d8c11a7aaeb`,
whose evaluator reports the pinned TLA+ Tools 1.7.4 JAR. No task contract,
prompt, source, or transition logic was written.

## Results

Four tasks passed both exhaustive directions, four timed out in both
directions, and two exposed infrastructure limitations. No semantic mismatch
was reported. State columns are generated / distinct / depth / TLC seconds.
Timeouts do not expose final state counts because the search did not exhaust.

| Rank | Task | Source bytes | Class | Oracle → candidate | Candidate → oracle |
|---:|---|---:|---|---|---|
| 1 | `asynchronous-termination-abstraction` | 4,783 | timeout | — / — / — / 60.009 | — / — / — / 60.004 |
| 2 | `bounded-blocking-queue` | 5,088 | pass | 13,913 / 1,600 / 16 / 0.746 | 13,913 / 1,600 / 16 / 0.754 |
| 3 | `asynchronous-byzantine-agreement` | 5,858 | timeout | — / — / — / 60.043 | — / — / — / 60.015 |
| 4 | `peterson-lock-refinement` | 6,038 | pass | 119 / 42 / 11 / 0.694 | 119 / 42 / 11 / 0.673 |
| 5 | `poison-pill-blocking-queue` | 6,053 | infrastructure | 2,452 / 2,109 / — / 0.728 | 2,452 / 2,109 / — / 0.700 |
| 6 | `disruptor-spmc` | 6,607 | timeout | — / — / — / 60.043 | — / — / — / 60.062 |
| 7 | `dining-philosophers` | 7,827 | pass | 403 / 67 / 29 / 0.655 | 403 / 67 / 29 / 0.659 |
| 8 | `resource-allocator-implementation` | 8,394 | pass | 82,115 / 17,701 / 16 / 1.593 | 82,115 / 17,701 / 16 / 1.557 |
| 9 | `safra-asynchronous-termination` | 8,615 | infrastructure | SANY failure | SANY failure |
| 10 | `bosco-one-step-core` | 8,832 | timeout | — / — / — / 60.030 | — / — / — / 60.071 |

The poison-pill source defines `Poison == CHOOSE v : TRUE`, while its imported
root configuration supplies `Poison = Poison`. `Poison` is an operator, not a
declared constant, so the current instance-based wrapper does not propagate
that root config override. Both directions parse, then terminate with TLC exit
75 after 2,452 generated states. This is the same class of configuration
override limitation exposed by Chameneos, not evidence of a semantic
difference between the identical modules.

The Safra root imports `Functions`, but that dependency is absent from its
task package. SANY exits 255 in both directions before TLC starts. The probe
therefore records infrastructure failure rather than timeout or semantic
failure.

## Interpretation and limitations

- Passing identity probes establish only finite equality of `Init` and `Next`
  over the declared state vector.
- Source byte size does not predict checker cost: four relatively small roots
  exceeded 60 seconds in each direction, while the resource allocator
  exhausted 17,701 states in under two seconds.
- Timed-out runs preserve progress tails but cannot claim exhaustive state
  counts or semantic equivalence.
- Imported invariants, liveness, fairness, deadlock directives, mutants,
  robustness scopes, and prompt fidelity remain outside this diagnostic.
- Every task and report preserves `official_pass: null`.

## Reproduction

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-gold-probe-smallest10-v2.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10.json \
  --probe-version declared-surface-smallest10-v2

uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-gold-probe-smallest10-v2.json \
  --check

uv run pytest tests/test_declared_surface_gold_probe_v2.py
```
