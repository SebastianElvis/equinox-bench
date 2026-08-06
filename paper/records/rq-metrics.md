# Derived metrics for the three research questions

The sources are `clean-evaluation-runs.json`,
`clean-task-mix-findings.json`, `clean-agent-process.json`, and
`clean-agent-behavior-insights.json`. The final artifact audit validates these
files against the 472-run plan.

The paper counts every planned attempt. An official pass is a success. Every
other final attempt is a failure.

## RQ1: pass rate and token efficiency

The pass rate is 57/472, or 12.1%.

Token efficiency is:

`1,000,000 * official passes / tokens from all planned attempts`

| Configuration | Planned | Passes | Pass rate | Recorded tokens | Passes / 1M tokens |
|---|---:|---:|---:|---:|---:|
| `claude-opus-5` | 118 | 23 | 19.5% | 14,114,415 | 1.63 |
| `claude-sonnet-5` | 118 | 10 | 8.5% | 14,458,488 | 0.69 |
| `gpt-5.6-sol` | 118 | 14 | 11.9% | 34,043,570 | 0.41 |
| `gpt-5.6-terra` | 118 | 10 | 8.5% | 19,806,687 | 0.50 |

The combined matrix records 82,423,160 tokens. Successful runs use a median of
73,746 tokens. Failed runs use a median of 155,124 tokens. The failed-run
median is 2.1 times the successful-run median.

The official examples pass 14.9% of planned attempts. The other public sources
pass 9.4%. Small interfaces pass 19.4%. Larger interfaces pass 5.0%. These
properties vary together.

## RQ2: effect of the evaluator checks

| Cumulative criterion | Passing attempts | Rate |
|---|---:|---:|
| Package build | 302/472 | 64.0% |
| Execution | 226/472 | 47.9% |
| Multiple state | 226/472 | 47.9% |
| Required behavior | 77/472 | 16.3% |
| Extra behavior | 66/472 | 14.0% |
| Official after accounting limit | 57/472 | 12.1% |

The two behavior checks do not pass 160 attempts that pass the first three
checks. Nine five-check passes exceed the accounting limit. This leaves 57
official passes.

The accounting limit removes 1 five-check pass from `claude-opus-5` and 8 from
`gpt-5.6-sol`. It removes no five-check pass from the other configurations.

## RQ3: failed checks and behavior direction

- 95 submissions reach no check.
- 75 valid submissions do not pass package build.
- 76 additional attempts do not pass execution or multiple state.
- 13 completed disagreements admit extra behavior only.
- 6 completed disagreements omit required behavior only.
- 128 completed disagreements fail both behavior directions.
- 82 completed comparisons agree with the source behavior.

The control calibration builds 100 positive controls and assesses 50 in both
directions. It passes 45 assessed controls. It detects 102 of 200 generated
negative controls. It misses 38, and 60 end with an execution error.

## Exploratory process evidence

All 472 planned attempts have a complete process trace. Failed runs use a
median of 41 tool calls. Passed runs use 33. Both groups use a median of 3
agent-run TLC calls. A tool timeout appears in 443 traces. Their pass rate is
11.3%, compared with 24.1% in the 29 traces without a timeout.

The process measures were selected after the evaluation. These contrasts do
not establish a cause.
