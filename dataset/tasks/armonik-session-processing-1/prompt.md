# Natural-language formalization task

## Model

Model session lifecycle coordination in a distributed task-graph scheduler.
`Session` is a denumerable set of session identifiers. The supplied finite
evaluation replaces the denumerability check with a finite-set check and uses
three sessions.

The lifecycle states are `SESSION_UNKNOWN`, `SESSION_OPENED`,
`SESSION_PAUSED`, `SESSION_ABORTED`, `SESSION_CLOSED`, `SESSION_PURGED`, and
`SESSION_DELETED`.

## State

Use exact variable `sessionState`, mapping every session to one lifecycle
state. Initially every session is unknown. Expose `vars` and the state sets
`UnknownSession`, `OpenedSession`, `PausedSession`, `AbortedSession`,
`ClosedSession`, `PurgedSession`, and `DeletedSession`.

## Communication

There are no explicit messages. Session actions abstract coordination over the
tasks and objects contained by a session. Each operation atomically changes a
nonempty set of sessions.

## Transitions

`OpenSessions(S)` changes unknown sessions to opened. `PauseSessions(S)`
changes opened sessions to paused. `ResumeSessions(S)` changes paused sessions
back to opened. `AbortSessions(S)` changes opened or paused sessions to
aborted. `CloseSessions(S)` changes opened, paused, or aborted sessions to
closed. `PurgeSessions(S)` changes closed sessions to purged.
`DeleteSessions(S)` changes purged sessions to deleted. Each action preserves
entries outside its argument.

`Terminating` is always an unchanged action. `Next` permits one lifecycle
operation for a subset of `Session`, or `Terminating`.

## Faults

Abort is an explicit lifecycle choice. Do not add process crashes, messages,
retries, partial cleanup, or restoration from purge or deletion.

## Fairness

For every session, weakly fair the singleton resume action. `Spec` combines
`Init`, the stuttering form of `Next`, and this fairness condition. Do not add
fairness to close, purge, delete, or abort.

## Properties

`TypeOk` requires every state entry to be one of the seven lifecycle values.
`PermanentDeletion` says deleted remains deleted. `PausedSessionEventualResolution`
says a paused session eventually becomes opened, aborted, or closed.

## Observable Interface

Expose constant `Session`; variable `sessionState`; operators `vars`,
`SP1Assumptions`, `TypeOk`, `Init`, `OpenSessions(S)`, `PauseSessions(S)`,
`ResumeSessions(S)`, `AbortSessions(S)`, `CloseSessions(S)`, `PurgeSessions(S)`,
`DeleteSessions(S)`, `Terminating`, `Next`, `Fairness`, `Spec`,
`PermanentDeletion`, and `PausedSessionEventualResolution`; and all state and
derived-set names described above.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Preserve exact
observable names and action parameters. Auxiliary definitions must not change
visible behavior.

## Source record
Grounded in the pinned [ArmoniK session-processing model](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/SessionProcessing1.tla),
[finite TLC configuration](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/SessionProcessing1.cfg),
and [project description](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/README.md).
