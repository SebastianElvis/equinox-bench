# Natural-language formalization task

## Model

Model one query on a sharded collection at a MongoDB secondary node while a
pending range deletion is applied. Model one shard, one collection, one query,
and the one document removed by the range deletion. The query began before the
migration that caused the deletion, so its range preserver will be invalidated
when the deletion is executed.

Use the fixed document set that contains 1 and 2. The range deletion removes
document 2. There are exactly two oplog-applier types: the range-delete
operation and the about-to-start signal.

## State

`V3` is a record with exactly two fields, one for each oplog-applier type.
The field `"RangeDeletionDeleteOp"` holds the state of the range-delete
operation applier. The field `"RangeDeletionAboutToStartSignal"` holds the
state of the about-to-start signal applier. Each field holds `"INIT"`,
`"UPDATED"`, or `"COMMITTED"`. `V1` is `"ONGOING"` or `"COMMITTED"`. `V5` is
`"RESTORE_START"`, `"SNAPSHOT_ADVANCED"`, `"DONE_OK"`, or `"KILLED"`.
`V4` is the set of documents visible to the query.
`V6` records whether the query may still use its protected
range. `V2` is the document set seen by an operation after it
advances its storage snapshot.

Initially both oplog appliers are at `INIT`, their batch is ongoing, and the
query is at `RESTORE_START` with an empty saved snapshot. The range preserver
is valid and the last-applied snapshot contains all documents.

## Communication

The about-to-start oplog entry communicates that a range deletion is coming by
invalidating the query's range preserver. The deletion oplog entry changes no
collection-visible state until the shared batch commits. Both entries are in
the same batch and their appliers may interleave with the query.

When both appliers have committed, batch commit removes document 2 from
`V2`. Advancing the query snapshot copies the current
`V2` into `V4` atomically.

## Transitions

Preserve these seven atomic action boundaries.

- One parameterized action advances one applier from `INIT` to `UPDATED`. It
  also invalidates the range preserver when the selected applier type is the
  about-to-start signal.
- A second parameterized action advances one updated applier to `COMMITTED`.
- The batch-commit action requires both appliers to be committed. It commits
  their batch and makes the range deletion visible in the last-applied
  snapshot.
- The snapshot-advance action advances the query from `RESTORE_START`. It
  saves the current last-applied snapshot.
- The killed-query action kills a snapshot-advanced query when its range
  preserver is invalid.
- The successful-query action completes a snapshot-advanced query when its
  range preserver is still valid.
- The terminal action stutters only after the query is finished and the batch
  is committed.

`Next` chooses one of those actions, including either applier type for each
parameterized applier action.

## Faults

Do not model network faults, crashes, rollback, multiple shards, multiple
queries, multiple collections, or separate oplog batches. The relevant race is
only the interleaving between the two appliers and query snapshot advancement.

## Fairness

The behavior permits stuttering. Apply weak fairness to query snapshot
advancement, both query outcomes, the existential updated-applier action, the
existential committed-applier action, batch commit, and the terminating action.

## Properties

The type invariant checks every state domain. The query safety property
requires a query that finishes successfully to have saved all documents. The
range-preserver safety property requires the preserver to be invalid whenever
the deleted document is absent from the last-applied snapshot.

The liveness properties require the deletion, invalidation, query completion,
both applier commits, and batch commit to occur eventually. The model-checking
wrapper also exposes `O1`, which says `V5` is not `"DONE_OK"`. Negate it
during counterexample search to show that a successful query execution exists.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: none
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`
- Actions: none
- Operators: `Init`, `Next`, `O1`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
