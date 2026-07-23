# Declared-surface automatic gold probe: smallest ten eligible roots

Date: 2026-07-21

## Purpose and selection

This diagnostic probes whether the existing bounded semantic evaluator can
instantiate exact imported specifications before curators invest in permanent
task contracts. It does not create task-side semantic contracts and does not
assess model difficulty.

The deterministic selector starts from
`registry/contract-scaffolding-audit.yaml`, retains tasks classified
`high_confidence_declared_surface` without a semantic contract, verifies an
exact outer-module header plus source definitions of `Init` and `Next`,
requires an imported TLC configuration, and orders eligible roots by imported
source byte length and task ID. It then takes the first ten.

Twenty-four smaller records were explicitly excluded before the cutoff:
twenty-three did not expose verifiable source definitions of both `Init` and
`Next`, and the CometBFT supervisor root had no imported configuration. These
are recorded in the machine-readable report rather than silently replaced.

## Probe construction

For each task, the runner:

1. verifies the imported root against the scaffolding-audit SHA-256;
2. creates a temporary `Solution.tla` by replacing only the verified module
   name in the outer header, and proves that reversing that replacement
   recovers the exact source bytes;
3. creates a temporary contract from the audit's declared constants and
   complete declared variable surface;
4. extracts only the `CONSTANT(S)` block from the first imported configuration;
5. runs the existing bidirectional bounded evaluator once, sequentially, in a
   Docker container with `--network none`; and
6. preserves `official_pass: null` regardless of the diagnostic result.

No transition, guard, helper, invariant, property, or permanent task file is
generated. Each semantic direction is capped at 60 seconds. The run used image
ID `sha256:94316897529011dc60e1f94c4ee35fc59844da70c20cf7e9ead72bedf8a73ad9`
and its pinned TLA+ Tools 1.7.4 JAR
(`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`).

## Results

Nine tasks passed exact bounded identity refinement and one exposed an
evaluator/configuration infrastructure limitation. No task timed out.
State columns are generated / distinct / depth / TLC seconds.

| Rank | Task | Source bytes | Class | Oracle → candidate | Candidate → oracle |
|---:|---|---:|---|---|---|
| 1 | `reusable-thread-barrier-core` | 849 | pass | 258 / 64 / 7 / 0.635 | 258 / 64 / 7 / 0.676 |
| 2 | `ewd426-self-stabilizing-token-ring` | 2,124 | pass | 295,488 / 46,656 / 1 / 1.128 | 295,488 / 46,656 / 1 / 1.104 |
| 3 | `synchronous-termination-abstraction` | 2,288 | pass | 3,851 / 129 / 1 / 0.699 | 3,851 / 129 / 1 / 0.671 |
| 4 | `kayadb-wal-crash-recovery` | 2,558 | pass | 66 / 30 / 7 / 0.729 | 66 / 30 / 7 / 0.670 |
| 5 | `split-waitset-blocking-queue` | 2,922 | pass | 13,913 / 1,600 / 16 / 0.752 | 13,913 / 1,600 / 16 / 0.759 |
| 6 | `btree-key-value-store-core` | 3,099 | pass | 31,226 / 2,641 / 9 / 0.774 | 31,226 / 2,641 / 9 / 0.786 |
| 7 | `auxiliary-variable-lock` | 3,158 | pass | 33 / 12 / 5 / 0.667 | 33 / 12 / 5 / 0.646 |
| 8 | `asyncio-lock-cancel-holder-bug` | 3,252 | pass | 1,586 / 295 / 8 / 0.687 | 1,586 / 295 / 8 / 0.680 |
| 9 | `spanning-tree-all-topologies` | 3,483 | pass | 25,768 / 3,984 / 4 / 0.848 | 25,768 / 3,984 / 4 / 0.854 |
| 10 | `chameneos-concurrency-game` | 3,691 | infrastructure | 0 / 0 / — / 0.636 | 0 / 0 / — / 0.643 |

The Chameneos source defines `Faded` and `MeetingPlaceEmpty` with unbounded
`CHOOSE`. Its imported root configuration supplies finite TLC overrides, but
these names are operators rather than declared constants. The current
instance-based semantic wrapper substitutes declared constants and variables
only, so the root-level config override is not propagated into either module
instance. SANY succeeds, then TLC reports the unbounded `CHOOSE` before
generating an initial state in both directions. This is an infrastructure
result, not a semantic mismatch.

## Interpretation and limitations

- A pass proves equality only for the imported finite scope and the complete
  declared state vector. It does not prove unbounded equivalence or task
  correctness.
- The probe deliberately ignores imported invariants, temporal properties,
  fairness, and deadlock directives because the bounded identity evaluator
  compares `Init` and `Next`.
- The scaffolding classification proves declaration mentions, not that the
  prompt's behavioral prose is faithful.
- Imported scopes vary substantially: the token-ring identity check reaches
  46,656 distinct states, while the auxiliary lock reaches only 12. These
  counts are evaluator feasibility evidence, not benchmark difficulty scores.
- Operator-definition overrides such as Chameneos require an evaluator feature
  or a manually audited shared-scope wrapper before a permanent contract can be
  calibrated.

## Reproduction

The reusable runner and report are:

- `scripts/run_declared_surface_gold_probe.py`
- `registry/declared-surface-gold-probe-smallest10.json`

Run or validate them with:

```sh
uv run python scripts/run_declared_surface_gold_probe.py
uv run python scripts/run_declared_surface_gold_probe.py --check
uv run pytest tests/test_declared_surface_gold_probe.py
```
