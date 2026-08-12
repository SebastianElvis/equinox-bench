# Verified numbers for the clean evaluation

The final audit is `clean-evaluation-audit.json`. It validates the planned
identities, digests, submissions, evaluator image, controls, process evidence,
and derived findings against the public matrix.

The paper applies one binary rule to the final matrix. An official pass is a
success. Every other planned attempt is a failure. An evaluator error is a
failed attempt under this rule. It does not prove that the candidate protocol
is wrong.

## Dataset

- The repository contains 207 task packages from 52 repositories.
- The `source_record` property is satisfied for 201 packages.
- The `bounded_execution` property is satisfied for 119 packages.
- The `task_definition` property is satisfied for 206 packages.
- The score plan contains the 118 bounded packages that also have a complete
  private source-state alias map.
- The release contains the 201 packages with complete license records.

## Clean run matrix

- Four agent and model configurations run once on 118 tasks.
- The plan contains 472 attempts.
- The final matrix contains 57 official passes and 415 failed attempts.
- The overall pass rate is 57/472, or 12.1%.
- The records contain 73 evaluator errors. The binary analysis counts them as
  failed attempts.
- Package validation rejects 95 submissions before check 1.
- The evaluator starts scoring 377 submissions.
- The generation retry ledger contains 394 provider or CLI failures.
- The archive contains the declared files for all 472 final submissions.

## Per-configuration outcomes

| Configuration | Planned | Evaluator errors | Passes | Rate | Task range | Passes / 1M tokens |
|---|---:|---:|---:|---:|---:|---:|
| `claude-opus-5` | 118 | 20 | 23 | 19.5% | 12.7%--27.1% | 1.63 |
| `gpt-5.6-sol` | 118 | 26 | 14 | 11.9% | 6.8%--17.8% | 0.41 |
| `claude-sonnet-5` | 118 | 11 | 10 | 8.5% | 4.2%--13.6% | 0.69 |
| `gpt-5.6-terra` | 118 | 16 | 10 | 8.5% | 4.2%--13.6% | 0.50 |

The ranges overlap. The paper describes the tested configurations. It does not
claim a reliability order from one attempt per task.

## Cumulative check survival

| Cumulative criterion | Passing attempts | Rate over 472 planned attempts |
|---|---:|---:|
| Package build | 302 | 64.0% |
| Execution | 226 | 47.9% |
| Multiple state | 226 | 47.9% |
| Required behavior | 77 | 16.3% |
| Extra behavior | 66 | 14.0% |
| Official after the accounting limit | 57 | 12.1% |

Nine of the 66 five-check passes exceed the accounting limit. This leaves 57
official passes. Build, execution, and multiple-state acceptance exceeds
five-check acceptance by 33.9 percentage points. It exceeds the official rate
by 35.8 points.

| Configuration | Five-check passes | Accounting failures | Official passes |
|---|---:|---:|---:|
| `claude-opus-5` | 24/118 (20.3%) | 1 | 23/118 (19.5%) |
| `claude-sonnet-5` | 10/118 (8.5%) | 0 | 10/118 (8.5%) |
| `gpt-5.6-sol` | 22/118 (18.6%) | 8 | 14/118 (11.9%) |
| `gpt-5.6-terra` | 10/118 (8.5%) | 0 | 10/118 (8.5%) |

Figure 3 includes the official stage after the five checks. Its endpoints
match Figure 2 and the per-configuration outcome table.

## Behavior directions

- The evaluator completes both behavior directions for 229 attempts.
- 82 completed comparisons agree with the source behavior.
- 147 completed comparisons disagree.
- 13 disagreements admit extra behavior only.
- 6 disagreements omit source behavior only.
- 128 disagreements fail both directions.
- 141 disagreements include extra behavior.
- 134 disagreements include omitted behavior.
- 243 planned attempts have no complete behavior comparison.

## Task composition

- Official TLA+ examples pass 34/228 attempts, or 14.9%.
- Other public sources pass 23/244 attempts, or 9.4%.
- Interfaces with at most four observable variables pass 45/232 attempts, or
  19.4%.
- Larger interfaces pass 12/240 attempts, or 5.0%.
- Concurrent tasks pass 39/224 attempts, or 17.4%.
- Distributed tasks pass 18/248 attempts, or 7.3%.
- 2 tasks pass every configuration, 89 pass none, and 27 are mixed.

Source, interface size, and protocol structure vary together. These splits do
not identify a cause.

## Controls and evaluator errors

- The source rewriter builds 100 of 118 positive controls.
- It completes both behavior directions for 50 controls.
- 45 of the 50 assessed positive controls pass.
- The rewriter cannot build 18 controls.
- The evaluator detects 102 of 200 generated negative controls.
- It misses 38 generated controls.
- Another 60 negative controls end with an execution error.
- The 73 evaluator errors affect 38 tasks.
- Four tasks have an evaluator error for all four configurations.

The controls are evaluator diagnostics. They do not admit a task or change a
candidate result. The paper reports their coverage and results directly.

## Process and resource evidence

- All 472 planned attempts have a complete process trace.
- The planned matrix records 82,423,160 tokens.
- Successful runs use a median of 73,746 tokens and 1,592.2 seconds.
- Failed runs use a median of 155,124 tokens and 1,696.5 seconds.
- Successful runs use a median of 33 tool calls and 3 agent-run TLC calls.
- Failed runs use a median of 41 tool calls and 3 agent-run TLC calls.
- A tool timeout appears in 443 traces. Their pass rate is 11.3%.
- The 29 traces without a timeout pass 24.1%.

These process contrasts are post-hoc. They do not show a cause.
