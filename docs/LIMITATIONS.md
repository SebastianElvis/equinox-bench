# Limitations and open work

This file audits the limitations of the evaluation against the current
records. The original audit date is 2026-08-06.
The campaign update below records the findings from 2026-11-17.

The paper states the same limitations in `paper/sections/limitations.tex` and
states the next steps in `paper/sections/discussion.tex`. Keep the three
consistent. An item that you close here also changes those two files.

| ID | Limitation | State | Closes when |
|----|------------|-------|-------------|
| L1 | No admitted task declares a liveness property | closed | All five packages pass bounded execution and enter the default plan. |
| L2 | The evaluator reported 73 infrastructure errors | closed | — |
| L3 | Scored tasks lack current behavior-comparison suitability records | open | Strict controls support every scored task. |
| L4 | The calibration gives no verdict for 72 negative controls | open | All 230 controls report a verdict. |
| L5 | Public sources and task properties vary together | open | Interface size varies inside one protocol family. |
| L6 | The process evidence is post-hoc | open | The plan declares the process measures before the run. |
| L7 | Prompt defects prevent attribution of every rejection to agent capability | open | An independent review measures prompt sufficiency. |
| L8 | One prompt omits the relation's function shape | closed | The prompt states the source shape, and new attempts produce decided scores. |

## Campaign update: 2026-11-17

The current calibration decides 79 of 115 positive controls.
All 79 controls pass.
The current calibration decides 158 of 230 negative controls.
The evaluator rejects all 158 controls.
The calibration gives no comparison verdict for the other controls.
The calibration runs trusted controls directly with TLC.
It tests the two behavior checks.
It does not test the complete submission pipeline in Docker.

The source review finds missing encodings, value shapes, guards, and state updates.
The review also finds source identifiers in 12 prompts.
The revised campaign uses new attempts on 78 revised prompts.
The revised campaign records higher success.
The remaining rejections do not isolate agent capability.
The paper must report this limit under L7.

Source review resolves the two earlier OpenCode + GLM-5.3 errors on `echo-wave-checker`.
The source relation maps ordered node pairs to Boolean values.
The two outputs instead use nested functions, and the earlier prompt does not state this distinction.
The revised prompt states the tuple domain.
The GLM campaign uses three new attempts on this prompt.
No new attempt has an evaluator infrastructure error.
L8 is closed.

## L1 — No admitted task declares a liveness property

Closed for the current dataset. The following five packages now pass
bounded execution and enter the default score plan.

- `chang-roberts-election`
- `priority-message-resource-pool`
- `readers-writers-fifo`
- `ring-credit-termination`
- `sequence-ring-multicast`

The package records cover the source checks in their finite scopes.
The resource pool uses a curator configuration to check all three progress
properties under the source fairness assumptions. Four of the five packages
replace other packages from the same source in the default plan.

The reported campaign used a frozen set of 115 tasks. Its results do not
measure candidate liveness. The current default plan contains 116 tasks.
The evaluator still compares bounded traces and does not establish fairness.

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

## L3 — Scored tasks lack current behavior-comparison suitability records

The dataset index records no satisfied bounded behavior comparison property.
It records two not-satisfied properties and 205 unknown properties.
The two negative records exclude `linux-qspinlock` and `bosco-one-step-core`.
The frozen campaign also excludes one package without a complete source-state alias map.
It retains 115 tasks.

The first campaign identified six control comparisons that exceeded the budget.
The current task set excludes the two tasks above.
The other four now pass the native positive controls:
`asynchronous-termination-abstraction`, `disruptor-mpmc`, `disruptor-spmc`, and
`unodb-olc-upsert-erase`.
The native calibration and the package suitability property are separate records.
The calibration does not close this limitation.

- [ ] Build strict behavior-comparison suitability records for every scored task.
- [ ] Require `bounded_behavior_comparison=satisfied` in each new experiment.
- [ ] Keep source-defined finite bounds. Do not shrink a bound to make a check finish.

## L4 — The calibration gives no verdict for 72 negative controls

The current calibration generates 230 negative controls for 115 tasks.
The evaluator rejects all 158 controls with a verdict.
The calibration gives no comparison verdict for the other 72 controls.
These limits leave 36 tasks without control evidence.
They do not establish that the evaluator accepts an incorrect control.

- [ ] Repair control generation and comparison. Run the calibration again.
- [ ] Report verdict coverage beside the rejection rate.
- [ ] Have an independent expert check the private behavior witnesses.
- [ ] Add a blinded review of those witnesses. A failure direction does not identify a root cause.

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

## L7 — Prompt sufficiency and failure attribution remain open

The paper reports prompt sufficiency as a research question.
The prompt review identifies defects that require 78 prompt revisions.
The revised campaign does not establish that every remaining prompt determines
the reference. Agent explanations and repeated failures do not establish this
property. A counterexample establishes a disagreement with the reference.
It does not identify the cause of that disagreement.

An audit must match the prompt version, submission digest, and evaluator
version. The reviewer must compare the disputed state or transition with the
exact public requirement. The current records provide no complete blinded
classification of the remaining failures.

- [ ] Ask independent experts to reconstruct behaviour from the public inputs.
- [ ] Review disputed requirements and counterexamples under a blinded procedure.
- [ ] Separate explicit requirement violations, prompt defects, evaluator defects, and unresolved cases.
- [ ] Hold the other components fixed when a comparison tests one repair.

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

The evaluator records a behavior-comparison timeout as `resource_limit`.
This verdict fails the check, and the attempt stays in the denominator.
An evaluator process or container failure gives `infrastructure_error`.
The attempt-level analysis excludes that infrastructure error.
The pass@3 analysis retains every planned task group.
The experiment must score one submission at a time on one declared host profile.
The paper must report host dependence as a limitation.
A source-derived positive control tests whether a task comparison finishes under that profile.
