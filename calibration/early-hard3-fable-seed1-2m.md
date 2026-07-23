# Three-task Fable 5 generous-budget diagnostic, seed 1

## Scope

This is early construction feedback. It is not an official score. The three
tasks have exact bounded bindings, but the full 150-task set is not calibrated.
Every frozen record therefore keeps `official_pass: null` and
`semantic_score: null`.

Claude Code with `claude-fable-5` received the current per-run generation
budget: 90 minutes, 2,000,000 tokens, 300 tool calls, 8 CPUs, and 16 GiB RAM.
The runs were offline and sequential.

## Results

| Task | Completion | Tokens | Tools | Candidate build | Bounded semantic result |
|---|---|---:|---:|---|---|
| Client-centric 2PL | Token limit | 2,083,157 | 15 | SANY failed | Not assessed |
| MVCC termination | Completed | 904,200 | 18 | Passed | Mismatch in both directions |
| TCP establishment | Token limit | 2,044,376 | 14 | Passed | Mismatch in both directions |

Client-centric 2PL ran for 1,673.532 seconds. It produced a candidate, but the
candidate did not pass SANY, so behavioral comparison was not valid.

MVCC ran for 1,527.637 seconds and stayed within the generous budget. Its
candidate passed package, SANY, TLC, observed-action, and basic non-vacuity
diagnostics. The bounded evaluator found a semantic mismatch in both behavioral
directions.

TCP ran for 1,143.356 seconds and crossed the token limit. Its candidate still
passed package, SANY, TLC, required-API, observed-action, and basic non-vacuity
diagnostics. The bounded evaluator found a semantic mismatch in both directions.
The valid mismatch evidence does not remove the separate budget failure.

## Interpretation

The large budget does not make these tasks trivially solvable. One of three
runs completed within budget, and none passed bounded behavioral equivalence.
This is useful difficulty evidence, but it is only a selected-task diagnostic.
It must not be reported as a pass rate or used in the official denominator.

The result also shows why syntax and TLC execution cannot define correctness:
both MVCC and TCP produced executable candidates, yet both disagreed with the
pinned upstream behavior.

## Evidence

Each task has a frozen `frontier-raw-...-v3.json` record and a redacted
`frontier-diagnostic-...-v3.json` record under `registry/`. The diagnostic
records hash-link the raw run, candidate, trajectory, stderr, and bounded
semantic sidecar. Raw working directories under `results/` are not committed.
