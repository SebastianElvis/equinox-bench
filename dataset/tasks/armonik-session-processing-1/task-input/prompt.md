# Natural-language formalization task

## Model

Model session lifecycle coordination in a distributed task-graph scheduler.
`Session` is a denumerable set of session identifiers. The supplied finite
evaluation replaces the denumerability check with a finite-set check and uses
three sessions.

The lifecycle states are `O16`, `O13`,
`O14`, `O10`, `O11`, `O15`, and
`O12`.

## State

Use exact variable `V1`, mapping every session to one lifecycle
state. Initially every session is unknown. Expose the state sets
`O19`, `O5`, `O6`, `O1`,
`O2`, `O9`, and `O3`.

## Communication

There are no explicit messages. Session actions abstract coordination over the
tasks and objects contained by a session. Each operation atomically changes a
nonempty set of sessions.

## Transitions

`A4(S)` changes unknown sessions to opened. `A5(S)`
changes opened sessions to paused. `A7(S)` changes paused sessions
back to opened. `A1(S)` changes opened or paused sessions to
aborted. `A2(S)` changes opened, paused, or aborted sessions to
closed. `A6(S)` changes closed sessions to purged.
`A3(S)` changes purged sessions to deleted. Each action preserves
entries outside its argument.

`A8` is always an unchanged action. `Next` permits one lifecycle
operation for a subset of `Session`, or `A8`.

## Faults

Abort is an explicit lifecycle choice. Do not add process crashes, messages,
retries, partial cleanup, or restoration from purge or deletion.

## Fairness

For every session, weakly fair the singleton resume action. `Spec` combines
`Init`, the stuttering form of `Next`, and this fairness condition. Do not add
fairness to close, purge, delete, or abort.

## Properties

`O18` requires every state entry to be one of the seven lifecycle values.
`O8` says deleted remains deleted. `O7`
says a paused session eventually becomes opened, aborted, or closed.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Session`
- Variables: `V1`
- Actions: `A1(S)`, `A2(S)`, `A3(S)`, `A4(S)`, `A5(S)`, `A6(S)`, `A7(S)`, `A8`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14`, `O15`, `O16`, `O17`, `O18`, `O19`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9`, `Spec`

## Deliverables

Write executable `Solution.tla` in direct TLA+. Preserve exact
observable names and action parameters. Auxiliary definitions must not change
visible behavior.
