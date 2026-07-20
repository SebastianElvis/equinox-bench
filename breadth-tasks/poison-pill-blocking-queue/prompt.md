# Natural-language formalization task

## Protocol

Model the poison-pill termination variant of the bounded blocking queue. Track active producers and consumers. After all producers terminate, a dedicated cleanup action inserts a poison value into the queue; consumers that read a poison value terminate. Producer shutdown must eventually lead to all consumers being permanently terminated.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block was mechanically extracted from the pinned upstream artifact and
its checker configuration. It is the only portion derived from executable
TLA+ rather than the linked upstream prose.

- Constants: `Producers`, `Consumers`, `BufCapacity`
- Variables: `B`, `P`, `C`, `buffer`, `waitSet`, `prod`, `cons`
- Initialization/transition/specification operators: `ConstInit`, `Init`, `Next`, `Spec`
- Upstream checker entry points: `SPECIFICATION Spec`

Operator spelling is exact.
