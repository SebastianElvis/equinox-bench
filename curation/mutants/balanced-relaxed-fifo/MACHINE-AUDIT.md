# Machine audit: balanced-relaxed-fifo

Audit date: 2026-07-20.

Status: **machine-ready at the declared safety-only abstraction boundary**.
This is machine evidence plus an Expert-B-style AI model review, not a human
expert sign-off.

## Frozen package

- Final task digest:
  `sha256:22cfce9aece8a39f4a87abaaad1af139bf13269ce44b8ac8f3bb06fa9315c724`
- Oracle module digest:
  `sha256:0c5bbda62cdbd65de28769d550a36c0efb154429116085870e368bce38513f5e`
- Direct submission digest:
  `sha256:8d1e2d273067ce8479c6670d2344771ef51c9df1f56680ce82061ed34c58d4e8`
- PlusCal submission digest:
  `sha256:5deb6c1a957ba8a976705d613254990367728cc837a0bfea6639440dc4aee5db`
- Pinned TLA+ Tools 1.7.4 JAR digest:
  `sha256:936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`
  (`TLC2 Version 2.19`, revision `5a47802`)
- Pinned container:
  `tla-agent-bench:local@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`

`validate-task --private`, `lint-contract`, both submission validators, SANY,
and `audit-evaluator-api` pass. The API audit sees one `Check.tla` wrapper and
12 configurations. Contract lint checks 4 type definitions and 12 observable
variables with no issue.

## Trace and mutation evidence

The serial trace audit passes all 40 witnesses: 20/20 intended traces are
admitted and 20/20 negative traces are rejected, with zero timeouts. Its
result is `trace-audit.json`
(`sha256:f5615befb9e4fa455164c40d20fa0712ee1f4d3170fcac0a4f163f4311da7cb0`).

All 14 retained concrete mutants are rejected by full scorer runs, with zero
timeouts and a 100% kill rate. Failures span negative exclusion, positive
inclusion, execution, under/over-specification, hidden safety, non-vacuity,
robustness, and the declared liveness-boundary check. The normalized record is
`audit.json`
(`sha256:680f475229d52032739d594b112a274d97588496b36a47e2c74431c6f195b239`).
Its results were evaluated against the pre-normalization task digest
`sha256:ee7a82f78fedac46ad4fd2af356f914cbdbd2df9d1dee525eb627217dff73cdc`;
the recorder then embedded the result digests and produced the final task
digest above, as designed.

The safety-property control combines the `rank-always-zero` semantic error
with candidate-authored `Safety == TRUE`. Candidate safety itself passes, but
the hidden exact-rank invariant fails after 107 distinct states, and the
submission fails six mandatory gates. This confirms that a vacuous submitted
property cannot hide wrong behavior. The control result is
`property-safety-true-wrong-rank.json`
(`sha256:297278173dca2a6b1fb92179df864de42aabe0e0322b1b5f16746fd6e7008955`).

No fairness counter-control applies: the task deliberately declares
`has_liveness: false`, `Liveness == TRUE`, no fairness assumptions, and zero
lassos. Probabilistic rank/delay and lock-freedom claims are outside this
finite safety abstraction.

## Golden scoring

Both direct TLA+ and genuinely translated PlusCal goldens pass all 10 gates
locally and in the pinned, networkless Docker image.

| Mode | Environment | Result digest | Distinct states |
|---|---|---|---:|
| direct TLA+ | local | `sha256:77d258338ef9039e24419f599cdccb60657ccccd791d198aa1dbafd799eabcc6` | 6,705,054 |
| PlusCal | local | `sha256:aee0e44d0125e85ba1ca33c3f80a2f319e424b53486d009a26f28bfd0f2a3b6a` | 6,705,054 |
| direct TLA+ | pinned Docker | `sha256:fc94b0df41dbfb6d87df03f5935dcb8394831a9b0d6edf4a26bb58d66fce4044` | 6,705,054 |
| PlusCal | pinned Docker | `sha256:c9b30f68462d29f52b9641fcb5f7a70d0cbf9f8bc4d1d1996bd3928d193fbb43` | 6,705,054 |

Direct and PlusCal have identical verdicts for all 37 scored checks. The 31
exhaustive, trace, safety, and property checks have exact state-count parity.
The six reachability checks intentionally stop at the first invariant witness;
their explored prefixes differ because the generated PlusCal expression order
changes which equivalent witness TLC encounters first. Each has the same
expected exit code 12, and both modes have the same aggregate state count.

The medium configuration exhausts 2,205,395 distinct states per traversal,
below its 2,500,000-state limit and 10-minute budget. Deadlock checking is
disabled intentionally because bounded terminal states after the operation
limits are legal, not protocol deadlocks.

## PlusCal provenance

The checked-in translation was regenerated with the pinned PlusCal translator,
not hand-authored. The generated actions are `PCEnqueue(self)`,
`PCStartDequeue(self)`, `PCCollectStep(self)`, and `PCValidateStep(self)`.
Each public adapter is exactly one generated-label call with a tagged,
injective tuple carrying every public parameter in order. The translated
module digest is
`sha256:9f48cdf3a19d84f96cb205b63f58f52579ad160877034b14e7a64857f243837b`.

## Delivery-anonymity evidence

The supervised CLI delivery was materialized in a fresh temporary workspace.
Its complete task-visible file set was `prompt.md`, `interface.yaml`, and the
three public configurations. A case-insensitive scan found none of the
descriptive task ID, paper title, author name, paper DOI, artifact DOI,
provenance field, difficulty field, or task-ID field. The Inspect path assigned
the stable opaque ID `scored-3b113451007f51d0`; its reduced interface likewise
omitted task ID, provenance, and difficulty. The generic Inspect/CLI redaction
regressions pass 16/16. This resolves the packaging requirement in
`private/DELIVERY.md`.

## Semantic boundary

The independent AI review accepts the task as a deterministic, fixed-zero-scan
and single-split-dequeue variant of the paper's balanced relaxed FIFO queue.
It does not claim to model randomized scan starts, arbitrary overlapping
dequeues, probabilistic rank/delay bounds, or component-level lock-freedom.

The descriptive task ID and lineage remain contamination-sensitive. They are
allowed in this private curator package but must not appear in the scored
agent-visible view. The delivery audit above verifies that boundary. Human
expert adjudication and the benchmark-wide blind-reconstruction process remain
separate release requirements; no AI review is represented as human sign-off.
