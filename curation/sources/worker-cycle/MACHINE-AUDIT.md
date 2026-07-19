# Independent worker cycle machine audit

Status: `networkless_docker_verified_pending_independent_expert_review`.

## Frozen local evidence

- Task digest:
  `sha256:bff1c3c9e22b24c2b3773b2bd984aeff54580e175aa8b6ce8ca02e8685d23830`.
- Oracle SHA-256:
  `1d23a2cca1bd8022649a7cefc9ba466730af35520d2442e7ebe5822e65e69246`.
- The direct oracle and a genuine cyclic PlusCal implementation pass all ten
  mandatory gates in the pinned, networkless evaluator image.
- All 40 trace witnesses (20 positive and 20 distinct negative) are
  machine-validated.
- All 14 retained semantic mutants are machine-distinguished (kill rate 1.0):
  twelve by targeted replay and two by full liveness scoring.
- Four fairness/lasso cases cover candidate ready progress, hidden reset
  progress, omitted fairness, and specifically omitted Finish fairness.
- `Safety == FALSE` and `Liveness == FALSE` counterfactuals fail specifically
  at the safety and liveness gates, confirming both required candidate
  operators are evaluated.

The two fairness mutants and two property counterfactuals evaluated task digest
`sha256:7610515f1ffd9d1a65610fb8b2be6c15850a2dcb11ac463db575391e4363ce58`.
Recording their hashes and freezing the rationale produced the task digest
above without changing the semantic modules or evaluator configurations.

Evidence SHA-256 digests:

- trace audit:
  `b610ba886e98e307fe7746ac786e953fdec614faf3294dc233961512ddd165ef`;
- mutant audit:
  `bd09cfcd94c3c0f09ccc8ce6cb4e742841f5196222d729cba7db8851b6c182cf`;
- fairness audit:
  `a8a43b79cb3093464a9b2c13fac6d40630d95eb753f324a499434d26ae8f78f4`;
- property counterfactual audit:
  `26f5137bdfe2a0bd4cecf2a8c302c9602981623820b3931f7d00546df0626c91`;
- final networkless Docker direct score:
  `f1d5dc5aae86e005908597a1690642c0189b0864898c3e3be728dde4ef9d570d`;
- final networkless Docker PlusCal score:
  `2eb3c31cff5a90b609d6026ce4deeab276f1932c70e73766ebc0e371dd41273d`.

Both official scores used evaluator image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`
with eight TLC workers and no network access.

## Observable API audit

The public manifest defines `Phase` exactly as
`{"idle", "ready", "done"}` and types `phase` as `[Proc -> Phase]`. The prompt
repeats the exact quoted representation and rejects alternative spellings or
unquoted model values.

Contract lint checks the type alias and observable variable with no issues.
The evaluator API audit finds ten private configurations, all using only the
approved `Check.tla` wrapper.

## Exhaustive scopes

| Scope | Generated states | Distinct states |
|---|---:|---:|
| edge (one worker) | 4 | 3 |
| small (two workers) | 19 | 9 |
| medium (three workers) | 82 | 27 |

All three required actions are reachable. In the three-worker exhaustive
scope, TLC observes 27 transitions for each of `Start`, `Finish`, and `Reset`.

## Direct/PlusCal equivalence

The PlusCal implementation is genuinely translated and contains a `while
(TRUE)` worker loop. Its generated program counter returns from `Reset` to
`Start`, correcting the former terminating implementation. The auxiliary
program counter is existentially ignored by observable refinement; the
projected `phase` transition system passes the same positive, negative,
safety, liveness, and robustness gates as direct TLA+.

## Fairness and candidate properties

Per-worker weak fairness makes the full three-action cycle progress. Removing
all fairness fails all four liveness diagnostics. Removing only Finish
fairness leaves done-to-idle progress intact but fails ready-to-done progress,
candidate `Liveness`, and the independently stated fairness obligation.

Candidate `Safety` and `Liveness` are checked in dedicated configurations.
Controlled false-property submissions establish that these checks are not
parse-only requirements. Hidden properties remain authoritative.

## Provenance limitation

This is a newly authored calibration anchor, not a paper-derived algorithm.
Lamport's *Specifying Systems* is cited for the formalism only. The source audit
records this distinction and the benchmark rights.

## Reproduction

```sh
uv run tlabench validate-task tasks/dev/worker-cycle --private
uv run tlabench lint-contract tasks/dev/worker-cycle
uv run tlabench audit-evaluator-api tasks/dev/worker-cycle
uv run tlabench audit-traces tasks/dev/worker-cycle \
  tasks/dev/worker-cycle/oracle --jobs 1 \
  --output curation/mutants/worker-cycle/trace-audit.json
uv run tlabench score tasks/dev/worker-cycle \
  tasks/dev/worker-cycle/oracle --docker \
  --image tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69 \
  --curation --workers 8 \
  --output curation/mutants/worker-cycle/direct-final-score.json
uv run tlabench score tasks/dev/worker-cycle \
  examples/submissions/worker-cycle/pluscal --docker \
  --image tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69 \
  --curation --workers 8 \
  --output curation/mutants/worker-cycle/pluscal-final-score.json
```

Independent Expert B review has not been performed and is not claimed.
