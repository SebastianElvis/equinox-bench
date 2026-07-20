# Natural-language formalization task

## Protocol

Specify the multiprocess implementation of Misra's graph-reachability algorithm. Concurrent workers compute the nodes reachable from a starting node, and the implementation must refine the sequential safety behavior.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block is mechanically extracted from the pinned upstream artifact and is
the only part of this prompt derived from TLA+ source rather than prose.

- Constants: `Nodes, Succ, Root, Procs, VARIABLES, marked, vroot, pc, u, toVroot`
- Variables: `marked, vroot, pc, u, toVroot`
- Initialization/transition/specification operators present upstream:
  `Init, Next, Spec`
- Upstream checker entry points: `INIT Init, NEXT Next`

The submission must expose the listed constants and variables and must expose
the initialization, next-state, and behavior operators used by the upstream
checker entry points. Operator spelling is exact.
