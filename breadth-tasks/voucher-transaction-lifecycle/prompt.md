# Natural-language formalization task

## Protocol

Specify the lifecycle of the Voucher Transaction System described in RFC 3506, using the upstream transaction-system model.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block is mechanically extracted from the pinned upstream artifact and is
the only part of this prompt derived from TLA+ source rather than prose.

- Constants: `V`
- Variables: `vState, vlcState`
- Initialization/transition/specification operators present upstream:
  `VInit, VNext, VSpec`
- Upstream checker entry points: `SPECIFICATION VSpec`

The submission must expose the listed constants and variables and must expose
the initialization, next-state, and behavior operators used by the upstream
checker entry points. Operator spelling is exact.
