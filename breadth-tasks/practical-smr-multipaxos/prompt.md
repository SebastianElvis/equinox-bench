# Natural-language formalization task

## Protocol

Specify practical MultiPaxos as state-machine replication. Servers replicate a log of command instances, process client reads and writes, reach an explicit termination condition, and preserve a client-visible linearizability property. Quorum handling and reply/commit processing must remain separate protocol steps.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block is mechanically extracted from the pinned upstream artifact and is
the only part of this prompt derived from TLA+ source rather than prose.

- Constants: `Replicas, Writes, Reads, MaxBallot`
- Variables: `msgs, node, pending, observed, pc`
- Initialization/transition/specification operators present upstream:
  `Init, InitPending, Next, Spec`
- Upstream checker entry points: `SPECIFICATION Spec`

The submission must expose the listed constants and variables and must expose
the initialization, next-state, and behavior operators used by the upstream
checker entry points. Operator spelling is exact.
