# ringmaster-checkpoint-coordination

## What it is

Specify checkpoint and backup coordination for a replicated service. One primary grants time-bounded checkpoint leases to secondaries, only one secondary may checkpoint at a time, checkpoint opportunities must rotate, and crash, recovery, link failure, clock-rate variation, timeout adaptation, and primary failover must be represented.

## Why it is chosen

It is an industrial Azure design artifact with explicit safety, liveness, failure, timing, and failover requirements, plus a documented subtle bug found by TLC.

## References

- [Upstream protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/CheckpointCoordination/MCCheckpointCoordination.tla)
- [Upstream prose used for the semantic prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/CheckpointCoordination/README.md)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt derivation

The importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest for
every copied file.

The semantic paragraph in `prompt.md` is derived only from the linked upstream
prose. No TLA+ comments or executable expressions were used to author that
paragraph. The Observable Interface was mechanically extracted after import:

- constants: `Node, Majority, VARIABLES, IsNodeUp, NetworkPath, Leader, ReplicatedLog, ExecutionCounter, LastVotePayload, CurrentLease, CanTakeCheckpoint, IsTakingCheckpoint, TimeoutCounter, LatestCheckpoint, MaxLog, MaxNat`
- variables: `IsNodeUp, NetworkPath, Leader, ReplicatedLog, ExecutionCounter, LastVotePayload, CurrentLease, CanTakeCheckpoint, IsTakingCheckpoint, TimeoutCounter, LatestCheckpoint`
- detected Init/Next/Spec-family definitions: `Init, Next, Spec`
- checker entry points: `SPECIFICATION Spec`

Package status: `prompt_ready`: the local upstream prose provides enough operational detail for this breadth-pass draft. Hidden semantic tests are not attached.
