# Natural-language formalization task

## Protocol

Model the fixed asyncio lock. Only waiting tasks may be canceled. A running task may acquire an unlocked lock when every task still named in the waiter sequence is canceled, rather than only when that sequence is empty. Preserve the waiter ordering, wakeup guard, release, and cancellation behavior documented for the historical fix.

## Deliverable

Write an executable TLA+ or PlusCal specification of this behavior. Preserve
the observable names below exactly; auxiliary state and helper operators are
allowed.

## Observable Interface

This block was mechanically extracted from the pinned upstream artifact and
its checker configuration. It is the only portion derived from executable
TLA+ rather than the linked upstream prose.

- Constants: `Tasks`, `running`, `acquired`, `waiting`, `wakeup`, `canceled`, `done`, `locked`, `unlocked`
- Variables: `waiters`, `lockState`, `taskStates`
- Initialization/transition/specification operators: `Init`, `Next`, `Spec`
- Upstream checker entry points: `SPECIFICATION Spec`

Operator spelling is exact.
