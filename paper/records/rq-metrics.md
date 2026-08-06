# Derived metrics for the three research questions

The sources are `clean-evaluation-runs.json`, `clean-task-mix-findings.json`,
`clean-agent-process.json`, `clean-agent-behavior-insights.json`, and
`clean-candidate-structure.json`. The final artifact audit validates these
files against the 472-run plan.

`scripts/generate-paper-macros` reads the same records and writes
`results-macros.tex`, which the paper uses. Every value below comes from that
file. Regenerate both together, or this document goes stale.

The paper counts every planned attempt. An official pass is a success. Every
other final attempt is a failure, including an evaluator error.

## RQ1: How often does an agent succeed, and where does it fail?

The pass rate is 57/472, or 12.1%.

Token efficiency is:

`1,000,000 * official passes / tokens from all planned attempts`

| Configuration | Planned | Passes | Pass rate | Passes / 1M tokens |
|---|---:|---:|---:|---:|
| `claude-opus-5` | 118 | 23 | 19.5% | 1.63 |
| `claude-sonnet-5` | 118 | 10 | 8.5% | 0.69 |
| `gpt-5.6-sol` | 118 | 14 | 11.9% | 0.41 |
| `gpt-5.6-terra` | 118 | 10 | 8.5% | 0.50 |

The combined matrix records 82,423,160 tokens and yields 0.69 successful runs
per million tokens. Successful runs use a median of 73,746 tokens. Failed runs
use a median of 155,124 tokens, which is 2.1 times the successful-run median.

The first check that rejects each planned attempt:

| First rejection | Runs |
|---|---:|
| Invalid submission, no check runs | 95 |
| G1 package build | 75 |
| G2 execution | 76 |
| G3 multiple state | 0 |
| G4 or G5, one direction | 17 |
| G4 and G5, both directions | 143 |
| Passes all five checks | 66 |

55 of the 95 invalid submissions omit a required file. Over the 304 attempts
that receive a verdict the pass rate is 18.8%, against 12.1% over all of them.

## RQ2: Which protocols do the agents fail?

The task set holds 11 protocol families. The best family passes 35.0% of its
planned attempts over 5 tasks, and 1 family passes no attempt at all.
`claude-opus-5` passes no attempt in 3 families, which hold 30 tasks and 120
planned attempts: memory reclamation, consensus and replicated state, and
election and termination.

| Split | Rate |
|---|---:|
| At most four observable variables | 19.4% |
| At least five observable variables | 5.0% |
| Canonical TLA+ examples | 14.9% |
| Other public sources | 9.4% |
| Canonical, small interface | 20.3% |
| Other source, small interface | 17.9% |
| Canonical, large interface | 5.0% |
| Other source, large interface | 5.0% |
| Concurrent | 17.4% |
| Distributed | 7.3% |

Holding interface size fixed almost removes the source-exposure gap. These
properties vary together, so no split identifies a cause.

Task outcomes: 89 tasks record no pass, 27 a mixed outcome, and 2 pass for
every configuration.

## RQ3: How does a failing candidate differ from the source?

The joint outcome of the two behavior gates over the 226 runs that pass the
three prerequisite gates:

| | G5 pass | G5 fail |
|---|---:|---:|
| **G4 pass** | 66 | 11 |
| **G4 fail** | 6 | 143 |

Two independent directions would give 102 double failures on this set. The
observed count is 143, at an association of phi = 0.83.

Surface structure over the 471 archived candidate modules: 17 omit an
observable variable, and 31 declare a variable beyond the declared interface,
17 of which also carry an invalid submission.

A group median suggests that a failing module is larger: 31 top-level
definitions for the runs that fail both directions against 17 for the runs
that pass every gate. Inside the 24 tasks that record both a pass and a
failure, no measure separates the two outcomes:

| Measure | Failing larger | Failing smaller | Tied |
|---|---:|---:|---:|
| Top-level definitions | 5 | 8 | 11 |
| Definitions with a prime | 1 | 5 | 18 |
| Disjuncts in `Next` | 2 | 3 | 19 |

The paired medians are 16.5 definitions for the failing candidate against 17.0
for the passing one.

## Instrument calibration

These values support Section 3 of the paper, not a research question. They
report the evaluator rather than the agents.

| Acceptance criterion | Rate over 472 planned attempts |
|---|---:|
| Package build, execution, and multiple state | 47.9% |
| Bounded trace equivalence | 14.0% |
| Official, after the accounting limit | 12.1% |

Build-and-run acceptance overstates bounded trace equivalence by 33.9
percentage points. The accounting limit removes a further 1.9 points.

The control calibration builds 100 positive controls and assesses 50 in both
directions. It passes 45 assessed controls. It detects 102 of 200 generated
negative controls, and it accepts none of them as equivalent.

## Exploratory process evidence

All 472 planned attempts have a complete process trace. Both the passing and
the failing group use a median of 3 agent-run TLC calls. Grouped by the first
check that rejects the run, the median rises: 2 for a prerequisite rejection, 3
for a behavior rejection, and 4 for a run that passes every check.

The process measures were selected after the evaluation. These contrasts do
not establish a cause.
