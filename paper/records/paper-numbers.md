# Verified numbers for the clean evaluation

The final audit is `clean-evaluation-audit.json`. It validates the planned
identities, digests, submissions, evaluator image, controls, process evidence,
and derived findings against the public matrix.

## Dataset

- The repository contains 207 task packages from 52 repositories.
- The `source_record` property is satisfied for 201 packages.
- The `bounded_execution` property is satisfied for 118 packages.
- The `task_definition` property is satisfied for 206 packages.
- All 118 packages that satisfy bounded execution enter the score plan.
- The release contains the 201 packages with complete license records.

## Clean run matrix

- Four agent and model configurations run once on 118 tasks.
- The plan contains 472 runs.
- All 472 runs have an eligible final generation record.
- The evaluator settles 399 official-score outcomes.
- It excludes 73 persistent evaluator infrastructure errors.
- The eligible outcomes contain 57 official passes, or 14.3% by run.
- The primary task-macro pass rate is 12.8% over 114 tasks with an eligible
  score.
- Four tasks have no eligible score.
- The scorer reaches a check for 304 submissions.
- Package validation rejects 95 submissions before check 1.
- The generation retry ledger contains 394 provider or CLI failures.
- The archive contains the declared files for all 472 final submissions.

## Per-configuration outcomes

| Configuration | Eligible | Passes | Rate | Task range | Passes / 1M tokens |
|---|---:|---:|---:|---:|---:|
| `claude-opus-5` | 98 | 23 | 23.5% | 15.3%--32.7% | 2.02 |
| `gpt-5.6-sol` | 92 | 14 | 15.2% | 8.7%--22.8% | 0.54 |
| `gpt-5.6-terra` | 102 | 10 | 9.8% | 3.9%--15.7% | 0.59 |
| `claude-sonnet-5` | 107 | 10 | 9.3% | 3.7%--15.0% | 0.75 |

The ranges overlap. The paper describes the tested configurations. It does not
claim a reliability order from one attempt per task.

## Cumulative check survival

| Check reached and passed | Runs | Rate over 399 eligible outcomes |
|---|---:|---:|
| Package build | 229 | 57.4% |
| Execution | 175 | 43.9% |
| Multiple state | 175 | 43.9% |
| Required behavior | 77 | 19.3% |
| Extra behavior | 66 | 16.5% |

Nine of the 66 five-check passes exceed the accounting budget. This leaves 57
official passes. Build, execution, and multiple-state acceptance exceeds
five-check acceptance by 27.3 percentage points. It exceeds the official rate
by 29.6 points.

## Behavior directions

- The evaluator completes both behavior directions for 229 runs.
- 82 completed comparisons agree with the source behavior.
- 147 completed comparisons disagree.
- 13 disagreements admit extra behavior only.
- 6 disagreements omit source behavior only.
- 128 disagreements fail both directions.
- 141 disagreements include extra behavior.
- 134 disagreements include omitted behavior.
- 170 eligible outcomes have no complete behavior comparison.

## Task composition

- Official TLA+ examples pass 34/191 eligible runs, or 17.8%.
- Other public sources pass 23/208, or 11.1%.
- Interfaces with at most four observable variables pass 45/202, or 22.3%.
- Larger interfaces pass 12/197, or 6.1%.
- Concurrent tasks pass 39/202, or 19.3%.
- Distributed tasks pass 18/197, or 9.1%.
- 2 tasks pass every eligible configuration, 85 pass none, and 27 are mixed.

Source, interface size, and protocol structure vary together. These splits do
not identify a cause.

## Controls and infrastructure exclusions

- The source rewriter builds 100 of 118 positive controls.
- It completes both behavior directions for 50 controls.
- 45 of the 50 assessed positive controls pass.
- The rewriter cannot build 18 controls.
- The evaluator detects 102 of 200 generated negative controls.
- It misses 38 generated controls.
- Another 60 negative controls end with an execution error.
- The 73 score exclusions affect 38 tasks.
- Four tasks have an exclusion for all four configurations.

The controls are evaluator diagnostics. They do not admit a task or change a
candidate failure. The paper reports their coverage and results directly.

## Process and resource evidence

- All 399 eligible outcomes have a complete process trace.
- Successful runs use a median of 73,746 tokens and 1,592.2 seconds.
- Failed runs use a median of 149,067.5 tokens and 1,671.4 seconds.
- Successful runs use a median of 33 tool calls and 3 agent-run TLC calls.
- Failed runs use a median of 40 tool calls and 2 agent-run TLC calls.
- A tool timeout appears in 372 traces. Their pass rate is 13.4%.
- The 27 traces without a timeout pass 25.9%.

These process contrasts are post-hoc. They do not show a cause.
