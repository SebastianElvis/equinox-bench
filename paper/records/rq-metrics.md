# Derived metrics for the four research questions

Source: `clean-evaluation-summary.json`, `clean-task-mix-findings.json`, and
`clean-agent-behavior-insights.json`. The final artifact audit validates these
files against all 192 public run records.

## RQ1: effectiveness and token efficiency

Token efficiency is:

`1,000,000 * official passes / tokens over all planned runs`

The primary result excludes the official TLA+ examples. It contains ten tasks.

| Agent and model | Runs | Passes | Pass rate | Recorded tokens | Passes / 1M tokens |
|---|---:|---:|---:|---:|---:|
| `claude-opus-5` | 30 | 9 | 30.0000% | 2,027,327 | 4.4393 |
| `claude-sonnet-5` | 30 | 8 | 26.6667% | 2,542,349 | 3.1467 |
| `gpt-5.6-sol` | 30 | 10 | 33.3333% | 3,578,247 | 2.7947 |
| `gpt-5.6-terra` | 30 | 7 | 23.3333% | 3,874,652 | 1.8066 |

The following table is the secondary all-task result.

| Agent and model | Runs | Passes | Pass rate | Recorded tokens | Passes / 1M tokens |
|---|---:|---:|---:|---:|---:|
| `claude-opus-5` | 48 | 25 | 52.0833% | 2,698,075 | 9.2659 |
| `claude-sonnet-5` | 48 | 20 | 41.6667% | 3,237,813 | 6.1770 |
| `gpt-5.6-sol` | 48 | 28 | 58.3333% | 4,768,547 | 5.8718 |
| `gpt-5.6-terra` | 48 | 25 | 52.0833% | 5,092,623 | 4.9091 |

The task-macro rate is 28.3333% (34/120) after exclusion of the official TLA+
examples. The rate for the official examples is 88.8889% (64/72).

Successful runs have median 45,989.5 tokens and 251.4935 seconds. Failed runs
have median 98,387 tokens and 570.311 seconds.

## RQ2: evaluator sensitivity

| Cumulative criterion | Passing runs | Rate |
|---|---:|---:|
| Package build | 177/192 | 92.1875% |
| Execution | 176/192 | 91.6667% |
| Multiple-state | 176/192 | 91.6667% |
| Required behavior | 120/192 | 62.5000% |
| Extra behavior | 98/192 | 51.0417% |

Build and execution alone overstate full acceptance by 40.625 percentage
points.

## RQ3: failure profile

- 98 runs pass all checks.
- 22 admit extra behavior and do not omit required behavior.
- 56 fail both behavior directions after they pass the first three checks.
- 1 fails execution and also fails both completed behavior comparisons.
- 1 fails package build. Its later failure markers record zero behavior
  comparisons.
- 14 submissions are invalid and reach no check.
- Behavior comparison runs for 177 build-valid packages.
- 98 completed comparisons agree and 79 disagree.
- All 79 disagreements admit extra behavior.
- 57 of those 79 also omit required behavior. No completed comparison omits
  behavior alone.

The audit reports zero evaluator infrastructure errors. Positive controls pass
16/16. The two negative controls are detected on all 16 tasks, for 32/32
detections.

## RQ4: task concentration and repeated-run stability

- 2 tasks pass all 12 attempts.
- 6 tasks pass no attempt.
- 8 tasks have mixed outcomes.
- All 64 model and task pairs contain three attempts.
- 28 pairs pass all three attempts.
- 28 pairs fail all three attempts.
- 8 pairs are mixed.
- Observed pass@3 is 36/64, or 56.25%.

## Exploratory process evidence

The outcome and resource analyses use all 192 runs. Process-feature contrasts
use 191 runs because one event trace has two malformed records.

- Failed runs have median 43 tool calls; passed runs have median 18.
- Failed runs have median 13 agent-run TLC calls; passed runs have median 5.5.
- A tool timeout appears in 103 complete traces. Their pass rate is 39.8%,
  compared with 64.8% in the 88 complete traces without a timeout.

We calculated these differences after the evaluation. Task difficulty can
cause both repair effort and failure. Thus, these results do not show a cause.
