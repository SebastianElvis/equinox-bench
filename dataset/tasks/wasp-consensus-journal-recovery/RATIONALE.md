# wasp-consensus-journal-recovery

## What it is

This model checks how a lagging consensus replica catches up after seeing
enough matching log-index reports. It also models quorum-based journal advance
and a changing set of correct replicas.

## Why it is chosen

The task has quorum recovery, dynamic failure membership, weak fairness, and a
real termination property. Its exact four-node model reaches 66,240 distinct
states in 18 seconds. The source and config were added to the Wasp repository
by a human author in 2022. We add no state transition, property, or bound.

## References

- [Pinned repository](https://github.com/iotaledger/wasp-legacy/tree/856bf7f214ebd3d95c737cfdf45db9d16afd02f3)
- [Executable model](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/chain/WaspChainConsensusJournal.tla)
- [TLC configuration](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/chain/WaspChainConsensusJournal_N4F1.cfg)
- [Authorship commit](https://github.com/iotaledger/wasp-legacy/commit/01f7c058de6d0321e499dec2ad9c5503b2194cf7)
- [Apache-2.0 license](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/LICENSE)

The importer copied the upstream files byte-for-byte. This is a recovery and
termination task, not a Byzantine agreement task.
