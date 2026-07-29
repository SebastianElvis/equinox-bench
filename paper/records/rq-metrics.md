# Derived metrics for the four research questions

Source: `paper/records/evaluation-runs.json`, saved on 2026-07-29.

An eligible run has no evaluator error. A successful run has
`official_pass: true`. The evaluation system records tokens under the
cache-excluding rule in `docs/EVALUATION.md`.

## RQ1: effectiveness and token efficiency

Token efficiency is:

`1,000,000 * successful eligible runs / tokens over all eligible runs`

| Agent and language-model configuration | Eligible | Successful | Solve rate | Recorded tokens | Successful runs / 1M tokens |
|---|---:|---:|---:|---:|---:|
| `claude-opus-5` | 31 | 20 | 64.5161% | 1,785,714 | 11.2000 |
| `claude-sonnet-5` | 31 | 17 | 54.8387% | 1,756,394 | 9.6789 |
| `gpt-5.6-sol` | 31 | 19 | 61.2903% | 2,761,754 | 6.8797 |
| `gpt-5.6-terra` | 30 | 17 | 56.6667% | 2,499,960 | 6.8001 |
| Pooled | 123 | 73 | 59.3496% | 8,803,822 | 8.2919 |

Token distribution over eligible runs:

| Outcome | Runs | Total tokens | Median | Q1 | Q3 |
|---|---:|---:|---:|---:|---:|
| All | 123 | 8,803,822 | 51,658 | 35,729 | 91,227 |
| Successful | 73 | 3,342,742 | 43,996 | 32,803 | 53,982 |
| Failed | 50 | 5,461,080 | 95,978 | 65,576 | 132,689 |

The quartiles use linear interpolation at index `(n - 1) * p`.

## RQ2: evaluator sensitivity

| Cumulative criterion | Passing eligible runs | Rate |
|---|---:|---:|
| Package build | 115/123 | 93.5% |
| Execution | 115/123 | 93.5% |
| Multiple-state | 115/123 | 93.5% |
| Required-behavior check | 93/123 | 75.6% |
| Extra-behavior check | 73/123 | 59.3% |

## RQ3: failure profile

- 73 runs pass all checks.
- 20 fail extra-behavior only.
- 22 fail both behavior-comparison directions.
- 2 fail package build, execution, and multiple-state.
- 6 fail submission validation and reach no check.

## RQ4: task concentration and repeated-run stability

- 8 tasks pass every eligible run.
- 5 tasks pass no eligible run.
- 3 tasks have mixed outcomes.
- 60 agent-task pairs have two eligible attempts.
- 34 pairs pass both attempts.
- 21 pairs fail both attempts.
- 5 pairs split.
- Paired agreement is `(34 + 21) / 60 = 91.7%`.
- 4 agent-task pairs lack two eligible attempts because an evaluator error
  removes at least one run.
