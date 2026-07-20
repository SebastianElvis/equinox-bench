# Natural-language formalization task

## Protocol

Specify a write-through cache between a bus and internal memory. Requests and replies pass through the cache, writes propagate to memory, and the cache implementation must refine the internal-memory specification.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block is mechanically extracted from the pinned upstream artifact and is
the only part of this prompt derived from TLA+ source rather than prose.

- Constants: `Send, Reply, InitMemInt, Proc, Adr, Val, QLen`
- Variables: `memInt, wmem, ctl, buf, cache, memQ`
- Initialization/transition/specification operators present upstream:
  `Init, LM_Inner_IInit, LM_Inner_INext, LM_Inner_ISpec, MCInitMemInt, M_IInit, M_INext, M_ISpec, Next, Spec`
- Upstream checker entry points: `SPECIFICATION Spec`

The submission must expose the listed constants and variables and must expose
the initialization, next-state, and behavior operators used by the upstream
checker entry points. Operator spelling is exact.
