# Open limitations

This section audits the limitations of the evaluation against the current
records. Date of the audit: 2026-08-06. Every limitation below still applies.
No limitation is stale.

The paper carries no Limitations section. The Future work paragraph of
`paper/sections/conclusion.tex` states each item as the next step instead. This
file is therefore the only complete record. Keep the two consistent: an item
that we close also changes that paragraph. Each item below states what closes
it.

## No admitted task declares a liveness property

Five packages declare a liveness property. None of the five satisfies bounded
execution, so none enters the score plan. The results therefore cover
safety-style behavior only. The five packages are `chang-roberts-election`,
`priority-message-resource-pool`, `readers-writers-fifo`,
`ring-credit-termination`, and `sequence-ring-multicast`. Each one records the
same defect: the bounded execution record does not match the current package
records.

To close: re-run the admission probe on the five packages and repair the stale
records. A package that then satisfies bounded execution enters the score plan.

## The evaluator reports 73 infrastructure errors

The final matrix counts 73 attempts as failures because the evaluator did not
reach a verdict. These errors affect 38 tasks. Four tasks report an error for
all four configurations: `chameneos-concurrency-game`,
`lamport-fast-mutual-exclusion`, `simplified-fast-paxos`, and
`unodb-olc-upsert-erase`. The binary rule keeps the denominator fixed, but an
evaluator error does not prove that the candidate protocol is wrong.

To close: find the root cause of the infrastructure error, repair it, and score
the 73 saved candidates again. The saved submissions make this a scoring-stage
re-run, not a generation re-run.

## The evaluator cannot score 60 of the 200 negative controls

The evaluator detects 102 of the 200 generated negative controls and misses 38.
The other 60 controls end with an execution error and never reach a verdict.
Over the 140 controls that ran, detection is 102/140. This is the same error
class as the item above.

To close: repair the same root cause and run the 200 controls again. A
detection rate over all 200 controls then replaces the two rates in the paper.

Two parts of this item stay open after that repair. No independent expert
formalization checks the private behavior witnesses, and no blinded review
checks them either. A failure direction identifies extra or omitted behavior;
it does not identify a root cause.

## Each configuration makes one attempt on each task

The evaluation reports pass@1. Neither executor sets a temperature, and neither
provider exposes a sampling seed, so a repeat run is not reproducible and the
four configurations carry no reliability order.

To close: run k attempts on each task and report pass@k. Note the cost: one
configuration over 118 tasks is one full generation campaign.

Two parts of this item do not close. Every imported source is public, so prompt
isolation cannot remove training-data exposure. Source, interface size, and
protocol structure vary together, so their outcome splits identify no cause.

## The process evidence is post-hoc

The evaluation plan did not select the process measures in advance. Task
difficulty can cause both more agent activity and a failed result, and a tool
timeout includes time in the request queue.

This item does not close for the reported campaign. To close it for a later
campaign: declare the process measures before the run.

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
timeouts. It reports them as `infrastructure_error`, not as candidate failures.
The experiment must score one submission at a time on one declared host
profile. The paper must report host dependence as a limitation. The
source-derived positive control detects a task whose comparison cannot complete
under that profile.
