# Natural-language formalization task

## Protocol

Specify a key-value store that offers snapshot isolation. The model must capture the store and its snapshot behavior and support checking snapshot-isolation safety; serializability is deliberately stronger than the behavior promised by the source.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block is mechanically extracted from the pinned upstream artifact and is
the only part of this prompt derived from TLA+ source rather than prose.

- Constants: `Key, Val, TxId`
- Variables: `store, tx, snapshotStore, written, missed`
- Initialization/transition/specification operators present upstream:
  `Init, Next, Spec`
- Upstream checker entry points: `SPECIFICATION Spec`

The submission must expose the listed constants and variables and must expose
the initialization, next-state, and behavior operators used by the upstream
checker entry points. Operator spelling is exact.
