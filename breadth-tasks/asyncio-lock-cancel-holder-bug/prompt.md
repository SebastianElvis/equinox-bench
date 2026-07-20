# Natural-language formalization task

## Protocol

Model the historical Python asyncio lock with tasks that may acquire, wait, release, or be canceled. Cancellation is allowed in every task state, including while a task holds the lock. If the holder is canceled, the lock remains held; a later acquirer joins the waiter queue, exposing the documented deadlock.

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
