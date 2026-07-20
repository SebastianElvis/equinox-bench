# Natural-language formalization task

## Protocol

Specify checkpoint and backup coordination for a replicated service. One primary grants time-bounded checkpoint leases to secondaries, only one secondary may checkpoint at a time, checkpoint opportunities must rotate, and crash, recovery, link failure, clock-rate variation, timeout adaptation, and primary failover must be represented.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block is mechanically extracted from the pinned upstream artifact and is
the only part of this prompt derived from TLA+ source rather than prose.

- Constants: `Node, Majority, VARIABLES, IsNodeUp, NetworkPath, Leader, ReplicatedLog, ExecutionCounter, LastVotePayload, CurrentLease, CanTakeCheckpoint, IsTakingCheckpoint, TimeoutCounter, LatestCheckpoint, MaxLog, MaxNat`
- Variables: `IsNodeUp, NetworkPath, Leader, ReplicatedLog, ExecutionCounter, LastVotePayload, CurrentLease, CanTakeCheckpoint, IsTakingCheckpoint, TimeoutCounter, LatestCheckpoint`
- Initialization/transition/specification operators present upstream:
  `Init, Next, Spec`
- Upstream checker entry points: `SPECIFICATION Spec`

The submission must expose the listed constants and variables and must expose
the initialization, next-state, and behavior operators used by the upstream
checker entry points. Operator spelling is exact.
