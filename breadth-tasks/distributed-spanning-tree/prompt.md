# Natural-language formalization task

## Protocol

Specify the fault-free distributed spanning algorithm from the upstream artifact. Preserve its OneParent property and termination.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block is mechanically extracted from the pinned upstream artifact and is
the only part of this prompt derived from TLA+ source rather than prose.

- Constants: `Proc, NoPrnt, root, nbrs, VARIABLES, prnt, rpt, msg`
- Variables: `prnt, rpt, msg`
- Initialization/transition/specification operators present upstream:
  `Init, Next, Spec`
- Upstream checker entry points: `INIT Init, NEXT Next`

The submission must expose the listed constants and variables and must expose
the initialization, next-state, and behavior operators used by the upstream
checker entry points. Operator spelling is exact.
