# Limitations and open work

This file audits the limitations of the evaluation against the current
records. Date of the audit: 2026-08-06.

The paper states the same limitations in `paper/sections/limitations.tex` and
states the next steps in `paper/sections/conclusion.tex`. Keep the three
consistent. An item that you close here also changes those two files.

| ID | Limitation | State | Closes when |
|----|------------|-------|-------------|
| L1 | No admitted task declares a liveness property | open | The five packages satisfy bounded execution. |
| L2 | The evaluator reported 73 infrastructure errors | closed | — |
| L3 | Six tasks exceed the behavior comparison budget | open | Strict controls replace the six legacy records. |
| L4 | The evaluator cannot score 60 of the 200 negative controls | open | All 200 controls report a verdict. |
| L5 | Public sources and task properties vary together | open | Interface size varies inside one protocol family. |
| L6 | The process evidence is post-hoc | open | The plan declares the process measures before the run. |

## L1 — No admitted task declares a liveness property

Five packages declare a liveness property. None of the five satisfies bounded
execution, so none enters the score plan. The results therefore cover
safety-style behavior only. The five packages are `chang-roberts-election`,
`priority-message-resource-pool`, `readers-writers-fifo`,
`ring-credit-termination`, and `sequence-ring-multicast`. Each one records the
same defect: the bounded execution record does not match the current package
records.

- [ ] Run the admission probe again on the five packages.
- [ ] Repair the stale bounded-execution records.
- [ ] Confirm that a repaired package enters the score plan.
- [ ] Update `paper/sections/conclusion.tex`.

## L2 — The evaluator reported 73 infrastructure errors

Closed for the reported campaign. The 73 errors had four causes. Each cause
was a defect in the evaluation system, not a candidate failure.

- A TLC evaluation error that a candidate causes, such as a state encoded as a
  record where the source uses a tuple, was read as an infrastructure error.
  It is a behavior mismatch.
- Ten task adapters did not declare a binding that their `behavior.cfg`
  states, so TLC rejected the generated wrapper config for every candidate on
  those tasks.
- The wrapper generator assumed that the source root declares every name it
  uses, and that the source and the candidate declare a name the same way.
  Neither holds. A name reached through EXTENDS, a name inside a nested
  unnamed INSTANCE, and a name the source defines while the candidate declares
  it all failed.
- The source comparison had one fixed budget of 120 seconds for each
  direction. A large source state graph needs more, and the timeout became an
  infrastructure error rather than a verdict.

One risk stays open. Nothing statically checks that every name in a task's
`behavior.cfg` resolves in the generated wrapper.

- [ ] Add a curator lint over the rendered wrapper and config. It catches this
      whole defect family without running TLC.

## L3 — Six tasks exceed the behavior comparison budget

Open until strict controls replace the six legacy records. The dataset now
records the `bounded_behavior_comparison` property. A new scored plan uses
`--require-behavior-suitability`. The first frozen plan keeps its historical
task identities. It does not change after scoring.

The behavior comparison enumerates the whole state graph of the source and of
the candidate, then compares the observable traces. Six tasks declare a finite
scope that bounded execution satisfies but that this comparison does not.

`linux-qspinlock` shows the shape. SANY accepts both modules. Both TLC runs
then reach the 600-second budget and stop, the source graph at 30,764 distinct
states with 4,893 states still on the queue and the queue still growing. A
larger budget does not close that gap, and the candidate graph behaves the
same way, so caching the source graph would not help either. The other five
are `asynchronous-termination-abstraction`, `bosco-one-step-core`,
`disruptor-mpmc`, `disruptor-spmc`, and `unodb-olc-upsert-erase`, which time
out on their positive controls.

This is a dataset-suitability defect, not an evaluator defect, and it predates
the repairs. Three of the four `linux-qspinlock` runs of the reported campaign
recorded the same infrastructure error. Every attempt on these tasks stays in
the denominator as a failed attempt, so the reported rate never counts them as
passes.

- [ ] Require `bounded_behavior_comparison=satisfied` in each new experiment.
- [ ] Complete the records of the 113 bounded tasks that remain `unknown`.
- [ ] Do not shrink a declared finite bound to make a task fit. A bound
      invented to satisfy a check is not a bound that the source states.

## L4 — The evaluator cannot score 60 of the 200 negative controls

The evaluator detects 102 of the 200 generated negative controls and misses
38. The other 60 controls end with an execution error and never reach a
verdict. Over the 140 controls that ran, detection is 102/140. This is the
same error class as L3.

- [ ] Repair the same root cause and run the 200 controls again.
- [ ] Replace the two rates in the paper with one detection rate over all 200
      controls.

Two parts stay open after that repair.

- [ ] Have an independent expert formalization check the private behavior
      witnesses.
- [ ] Add a blinded review of those witnesses. A failure direction identifies
      extra or omitted behavior. It does not identify a root cause.

## L5 — Public sources and task properties vary together

Every imported source is public, so prompt isolation cannot remove
training-data exposure. Source, interface size, and protocol structure vary
together, so their outcome splits identify no cause.

- [ ] Vary interface size inside one protocol family.
- [ ] Report verdict coverage beside the rate.

The former item on this heading, that each agent made one attempt, is closed.
The campaign now runs three attempts on each task and reports pass@3.

## L6 — The process evidence is post-hoc

The evaluation plan did not select the process measures in advance. Task
difficulty can cause both more agent activity and a failed result, and a tool
timeout includes time in the request queue. This item does not close for the
reported campaign.

- [ ] Declare the process measures before a later run.

# Resolved design decisions

This section records the decisions for the former deferred items.

## PlusCal submissions

The benchmark accepts direct TLA+ only. It does not accept PlusCal
submissions. A transparent translation mode needs a complete mechanical rule
for generated adapters. The project has no such rule. Source packages can
still contain PlusCal because the curator preserves upstream files.

## Public prompt wording and source isolation

All public prompts now request direct TLA+. Package validation rejects stale
PlusCal submission wording in the dataset audit. Public prompt validation also
rejects a source-record section, a URL, a DOI, and a public repository
location. The scored interfaces use generated aliases for source variables,
actions, and nonstandard operators.

Run `uv run tlacurator sync` after a prompt edit. Run the task-package
validation before release. Existing evaluator audit records that pin an old
task digest remain historical records. Do not reuse an old run as a result for
the new prompt digest.

## Resource dependence of exhaustive execution

TLC exhaustive termination is resource-dependent. A fixed state or depth
threshold would define a different check. It would not show that TLC completed
the declared finite model. The project therefore keeps the execution check as
normal exhaustive termination under a declared wall-clock profile.

The evaluator uses a different accounting rule for behavior-comparison
timeouts. It reports them as `infrastructure_error`, not as candidate
failures. The experiment must score one submission at a time on one declared
host profile. The paper must report host dependence as a limitation. The
source-derived positive control detects a task whose comparison cannot
complete under that profile.
