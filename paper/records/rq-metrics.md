# Derived metrics for the three research questions

The sources are `clean-evaluation-summary.json`,
`clean-task-mix-findings.json`, and
`clean-agent-behavior-insights.json`. The final artifact audit validates these
files against the 472-run plan.

## RQ1: pass rate and token efficiency

The primary task-macro pass rate is 12.8%. The eligible-run rate is 57/399, or
14.3%. Four planned tasks have no eligible score.

Token efficiency is:

`1,000,000 * official passes / tokens from eligible outcomes`

| Configuration | Eligible | Passes | Pass rate | Recorded tokens | Passes / 1M tokens |
|---|---:|---:|---:|---:|---:|
| `claude-opus-5` | 98 | 23 | 23.5% | 11,394,879 | 2.02 |
| `claude-sonnet-5` | 107 | 10 | 9.3% | 13,297,741 | 0.75 |
| `gpt-5.6-sol` | 92 | 14 | 15.2% | 25,830,542 | 0.54 |
| `gpt-5.6-terra` | 102 | 10 | 9.8% | 16,938,185 | 0.59 |

The combined matrix records 67,461,347 tokens. Successful runs use a median of
73,746 tokens. Failed runs use a median of 149,067.5 tokens. The failed-run
median is 2.0 times the successful-run median.

The official examples pass 17.8% of eligible runs. The other public sources
pass 11.1%. Small interfaces pass 22.3%. Larger interfaces pass 6.1%. These
properties vary together.

## RQ2: effect of the evaluator checks

| Cumulative criterion | Passing runs | Rate |
|---|---:|---:|
| Package build | 229/399 | 57.4% |
| Execution | 175/399 | 43.9% |
| Multiple state | 175/399 | 43.9% |
| Required behavior | 77/399 | 19.3% |
| Extra behavior | 66/399 | 16.5% |

The two behavior checks reject 109 candidates that pass the first three
checks. Nine five-check passes exceed the accounting budget. This leaves 57
official passes.

## RQ3: failed checks and behavior direction

- 95 submissions reach no check.
- 75 runs fail package build and all later checks.
- 54 additional runs fail execution or multiple-state.
- 13 completed disagreements admit extra behavior only.
- 6 completed disagreements omit required behavior only.
- 128 completed disagreements fail both behavior directions.
- 82 completed comparisons agree with the source behavior.

The control calibration builds 100 positive controls and assesses 50 in both
directions. It passes 45 assessed controls. It detects 102 of 200 generated
negative controls. It misses 38, and 60 end with an execution error.

## Exploratory process evidence

All 399 eligible outcomes have a complete process trace. Failed runs use a
median of 40 tool calls. Passed runs use 33. Failed runs use a median of 2
agent-run TLC calls. Passed runs use 3. A tool timeout appears in 372 traces.
Their pass rate is 13.4%, compared with 25.9% in the 27 traces without a
timeout.

The process measures were selected after the evaluation. These contrasts do
not establish a cause.
