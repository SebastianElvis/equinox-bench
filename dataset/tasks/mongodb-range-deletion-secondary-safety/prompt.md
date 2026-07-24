# Natural-language formalization task

## Model

Model one query on a sharded collection at a MongoDB secondary node while a
pending range deletion is applied. Model one shard, one collection, one query,
and the one document removed by the range deletion. The query began before the
migration that caused the deletion, so its range preserver will be invalidated
when the deletion is executed.

Use the fixed document set `DOCS` containing 1 and 2. The document
`DOC_REMOVED_BY_RANGE_DELETER` is 2. There are exactly two oplog-applier types:
the range-delete operation and the about-to-start signal.

## State

`opApplierState` maps each oplog-applier type to `INIT`, `UPDATED`, or
`COMMITTED`. `batchState` is `ONGOING` or `COMMITTED`. `queryState` is
`RESTORE_START`, `SNAPSHOT_ADVANCED`, `DONE_OK`, or `KILLED`.
`querySnapshot` is the set of documents visible to the query.
`rangePreserverIsValid` records whether the query may still use its protected
range. `lastAppliedSnapshot` is the document set seen by an operation after it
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
`lastAppliedSnapshot`. Advancing the query snapshot copies the current
`lastAppliedSnapshot` into `querySnapshot` atomically.

## Transitions

Preserve these exact source action boundaries.

- `OP_UPDATED(opType)` advances one applier from `INIT` to `UPDATED`. It also
  invalidates the range preserver when `opType` is the about-to-start signal.
- `OP_COMMITTED(opType)` advances one updated applier to `COMMITTED`.
- `BATCH_COMMITTED` requires both appliers to be committed, commits their
  batch, and makes the range deletion visible in the last-applied snapshot.
- `Q_ADVANCE_SNAPSHOT` advances the query from `RESTORE_START` and saves the
  current last-applied snapshot.
- `Q_KILLED` kills a snapshot-advanced query when its range preserver is
  invalid.
- `Q_PROCEED` completes a snapshot-advanced query when its range preserver is
  still valid.
- `TERMINATING` stutters only after the query is finished and the batch is
  committed.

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

`TypeOK` checks every state domain. `QueryShouldReadAllDocs` requires a query
that finishes successfully to have saved all documents.
`RangePreserverShouldBeInvalidatedBeforeRangeDeletionGetsVisible` requires
the range preserver to be invalid whenever the deleted document is absent from
the last-applied snapshot.

`RangeDeletionIsExecuted`, `RangePreserverIsInvalidated`, and `Termination`
require the deletion, invalidation, query completion, both applier commits, and
batch commit to occur eventually. The model-checking wrapper also exposes
`BaitQueryOk`, which can be negated during counterexample search to show that a
successful query execution exists.

## Observable Interface

Expose exactly:

- Variables: `opApplierState`, `batchState`, `queryState`, `querySnapshot`,
  `rangePreserverIsValid`, `lastAppliedSnapshot`
- Actions: `OP_UPDATED(opType)`, `OP_COMMITTED(opType)`, `BATCH_COMMITTED`,
  `Q_ADVANCE_SNAPSHOT`, `Q_KILLED`, `Q_PROCEED`, `TERMINATING`
- Operators: `DOCS`, `DOC_REMOVED_BY_RANGE_DELETER`, `OpApplierType`, `vars`,
  `Init`, `TypeOK`, `Next`, `Fairness`, `Spec`, `QueryShouldReadAllDocs`,
  `RangePreserverShouldBeInvalidatedBeforeRangeDeletionGetsVisible`,
  `RangeDeletionIsExecuted`, `RangePreserverIsInvalidated`, `Termination`,
  `BaitQueryOk`

There are no declared constants in this source model.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.
Preserve the exact observable names and action parameters. Auxiliary helpers
are allowed.

## Source record
This task is grounded only in MongoDB's pinned
[model](https://github.com/mongodb/mongo/blob/ddcda7a3b670c3d3b7cbc08f912723fa3d2ba7af/src/mongo/tla_plus/Sharding/RangeDeletionsSecondaryNodes/RangeDeletionsSecondaryNodes.tla),
[model-checking wrapper](https://github.com/mongodb/mongo/blob/ddcda7a3b670c3d3b7cbc08f912723fa3d2ba7af/src/mongo/tla_plus/Sharding/RangeDeletionsSecondaryNodes/MCRangeDeletionsSecondaryNodes.tla),
and [finite configuration](https://github.com/mongodb/mongo/blob/ddcda7a3b670c3d3b7cbc08f912723fa3d2ba7af/src/mongo/tla_plus/Sharding/RangeDeletionsSecondaryNodes/MCRangeDeletionsSecondaryNodes.cfg).
