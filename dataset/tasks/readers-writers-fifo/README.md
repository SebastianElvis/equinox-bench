# FIFO readers-writers admission

## Summary

Actors enqueue read or write requests in a single FIFO queue. Compatible
readers may be admitted while writers require exclusive access, and active
actors later finish.

## Why selected

This task is an accessible shared-memory anchor that still requires queue
ordering, compatibility, and nontrivial action guards. It provides a bridge
between simple phase machines and harder lock or concurrent-data-structure
tasks.

## Criteria

**Required behavior.**

The public task description in `task-input/prompt.md` defines the
required behavior. The candidate must implement the observable
interface in `task-input/interface.yaml`.

The source adapter preserves the three observable variables and
maps the public actions `RequestRead`, `RequestWrite`, `Admit`,
and `Finish` to the source actions `TryRead`, `TryWrite`,
`ReadOrWrite`, and `Stop`, respectively.

The actor domain consists of the integers from 1 through
`NumActors`, consistent with the pinned source model.

**Behavior discriminators.**

- The queue preserves FIFO order across read and write requests.
- A writer requires exclusive access to the shared resource.
- Multiple readers may be active simultaneously.
- Readers cannot bypass an earlier blocked write request.
- Duplicate queued requests are prohibited separately for each
  actor and mode.
- An actor may have pending requests of different modes and may
  issue a request while already active.
- Admission consumes exactly one request from the queue head.
- Finishing removes exactly one nondeterministically selected
  active actor and preserves the request queue.

Accepting arbitrary compatible requests would preserve mutual
exclusion while violating FIFO behavior.

**Scope and assumptions.**

The finite configurations use the same integer-based actor domain
as the pinned source.

- The edge configuration uses one actor.
- The small configuration uses three actors for the behavior comparison.
- The medium configuration retains the two-actor case.

The behavior configuration uses three actors, matching the
official model-checking configuration.

**Fairness and liveness.**

The source applies weak fairness separately to each actor's read
and write request actions. It also applies weak fairness to the
admission action and to the aggregate termination action.

The aggregate termination action nondeterministically selects an
active actor. The source makes no independent fairness assumption
about the termination of each individual actor.

FIFO ordering prevents later requests from bypassing a blocked
request at the head of the queue. When a writer reaches the head,
additional readers cannot be admitted ahead of it. The active
reader set is finite and can only decrease while the writer
remains blocked.

Weak fairness of the termination action therefore ensures that
the existing readers eventually finish. Once the writer becomes
eligible, weak fairness of admission ensures that it is admitted.
An active writer similarly prevents further admissions until
it finishes.

Together with weak fairness of request generation, these
conditions support repeated access to both modes for every actor.

The original TLC configuration checks `TypeOK`, `Safety`, and
`Liveness` under the unchanged source specification. TLC explored
21,527 distinct states with three actors and found no violation.

The existing weak fairness assumptions are sufficient for the
declared liveness property in the checked finite configuration.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
<!-- tlacurator:gaps:end -->

## Source record

The task is adapted from the MIT-licensed official TLA+ Examples dataset,
specifically its FIFO readers-writers lineage. The benchmark prompt, observable
API, bounded configurations, and hidden behavioral records are curated for
this evaluation.

**References.**

- [Official TLA+ ReadersWriters modules](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ReadersWriters)
