# MongoDB secondary range-deletion safety

## What this task is

This task asks an agent to reconstruct the race between a query advancing its
storage snapshot and two oplog appliers that signal and execute a range
deletion on a MongoDB secondary.

## Why it was chosen

- It models a production storage race with clear operational comments.
- It separates invalidation, deletion, batch commit, and query advancement.
- Its exact upstream config checks two ordering properties and three progress
  properties under explicit fairness.
- Its 39-state graph is a useful small anchor for evaluator debugging.

The task is source-ready but not semantically calibrated.

## References

- [Pinned repository](https://github.com/mongodb/mongo/tree/ddcda7a3b670c3d3b7cbc08f912723fa3d2ba7af)
- [Main model](https://github.com/mongodb/mongo/blob/ddcda7a3b670c3d3b7cbc08f912723fa3d2ba7af/src/mongo/tla_plus/Sharding/RangeDeletionsSecondaryNodes/RangeDeletionsSecondaryNodes.tla)
- [Model-checking wrapper](https://github.com/mongodb/mongo/blob/ddcda7a3b670c3d3b7cbc08f912723fa3d2ba7af/src/mongo/tla_plus/Sharding/RangeDeletionsSecondaryNodes/MCRangeDeletionsSecondaryNodes.tla)
- [Finite configuration](https://github.com/mongodb/mongo/blob/ddcda7a3b670c3d3b7cbc08f912723fa3d2ba7af/src/mongo/tla_plus/Sharding/RangeDeletionsSecondaryNodes/MCRangeDeletionsSecondaryNodes.cfg)
- [File-level CC BY 3.0 US notice](https://github.com/mongodb/mongo/blob/ddcda7a3b670c3d3b7cbc08f912723fa3d2ba7af/src/mongo/tla_plus/Sharding/RangeDeletionsSecondaryNodes/RangeDeletionsSecondaryNodes.tla#L1-L6)
