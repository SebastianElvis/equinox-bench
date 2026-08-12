# Natural-language formalization task

## Model

Model the abstract task lifecycle of a distributed scheduler. `Task` is a
denumerable set of task identifiers. The supplied finite evaluation replaces
the denumerability test with a finite-set test and uses three tasks.

The lifecycle states used at this refinement level are `O33`,
`O28`, `O30`, `O21`, `O27`, and
`O25`.

## State

Use the exact variable `V1`. It maps each member of `Task` to one
lifecycle state. Initially every task is unknown. Expose the state sets `O39`,
`O15`, `O17`, `O2`,
`O14`, and `O11`.

## Communication

There are no explicit messages or channels. Scheduler operations coordinate
tasks by atomically changing the state of a nonempty set of task identifiers.

## Transitions

`A5(T)` changes a nonempty subset of unknown tasks to registered.
`A7(T)` changes registered tasks to staged. `A2(T)` changes
registered or staged tasks directly to processed. `A1(T)` changes
staged tasks to assigned. `A6(T)` returns assigned tasks to staged.
`A4(T)` changes assigned tasks to processed. `A3(T)`
changes processed tasks to finalized. Each action leaves every task outside
its argument unchanged.

`A8` is an unchanged step enabled when there are no assigned or
processed tasks. `Next` permits one of the parameterized lifecycle actions for
some subset of `Task`, or `A8`.

## Faults

Do not add workers, retries, crashes, message loss, or failure states. Release
is an ordinary scheduler choice. Discard is an abstract bypass from registered
or staged to processed.

## Fairness

For every task, apply strong fairness to processing that singleton task and
weak fairness to finalizing that singleton task. `Spec` combines `Init`, the
stuttering form of `Next`, and these fairness conditions.

## Properties

`O38` requires `V1` to map every task into the six allowed states.
`O13` says that reaching finalized is permanent.
`O5` says an assigned task eventually becomes staged or
processed. `O7` says a task that is assigned infinitely often
eventually becomes processed. `O6` says a processed task
eventually becomes finalized. `O8` gives the three stable
outcomes permitted after a task becomes registered.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Task`
- Variables: `V1`
- Actions: `A1(T)`, `A2(T)`, `A3(T)`, `A4(T)`, `A5(T)`, `A6(T)`, `A7(T)`, `A8`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14`, `O15`, `O16`, `O17`, `O18`, `O19`, `O2`, `O20`, `O21`, `O22`, `O23`, `O24`, `O25`, `O26`, `O27`, `O28`, `O29`, `O3`, `O30`, `O31`, `O32`, `O33`, `O34`, `O35`, `O36`, `O37`, `O38`, `O39`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9`, `Spec`

## Deliverables

Write executable `Solution.tla` in direct TLA+. Preserve the exact
observable names and action parameters. Auxiliary definitions are allowed but
must not change visible behavior.
