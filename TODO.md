# Resolved design decisions

This file records the decisions for the former deferred items.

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
