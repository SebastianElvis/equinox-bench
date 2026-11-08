# Natural-language formalization task

## Model

Augment the supplied two-process abstract lock with a history variable and a
stuttering variable so its atomic acquire behavior refines the two-process turn lock's
three-step acquire protocol. Process identities are 1 and 2.

## State

The inherited abstract lock state contains `V3` and `V2`. `V1` remembers
the two-process turn lock's turn value. `V4` is either the stuttering module's `O20` sentinel or
a record identifying an `"l1"` acquisition, its process context, and a
remaining value of 1 or 2. This stutter record has the fields `"id"`,
`"ctxt"`, and `"val"`. The `"id"` field holds the action id `"l1"`, the
`"ctxt"` field holds the acquiring process, and the `"val"` field holds the
remaining value.

Initially the abstract lock is initialized, `V1` is 1, and `V4` is `O20`.
`O20` is a record with one field named "top" and value "top".

## Shared-memory interaction

Ordinary noncritical, critical, and unlock actions take one abstract-lock step
without changing history and without post-stuttering. Acquisition uses the
abstract acquire step followed by two explicit stuttering steps. During the
first of those, history records that the two-process turn lock's turn is the other process.

## Transitions

- `O7(A)` performs action `A` without changing `V1`.
- `O8(A)` performs `A` only when `V4` is `O20` and leaves `V4` unchanged.
- `O11` adds one or more post-stutter steps to an action. `O12` adds them
  before an action. Their stutter record contains the supplied action id,
  context, and initial value. Each stutter step leaves the inherited state
  unchanged and applies `decr` until the value reaches `bot`.
- `O4` and `O5` are the corresponding optional post-stutter and pre-stutter
  operators. They execute `A` directly when `initVal` equals `bot`.
- `O14` states that repeated `decr` applications from each member of `Sigma`
  reach `bot`. `O1` is its equivalent finite-set recursion for TLC.
- `O17(self)` wraps the inherited acquire action with two post-stutter steps.
  When the stutter record moves to remaining value 1, set `V1` to `O9(self)`;
  otherwise preserve it.
- `O19(self)` combines the inherited noncritical step, the augmented acquire,
  the inherited critical step, and the inherited unlock step. The three
  inherited steps do not add stuttering.
- `O2` is the augmented initial predicate. `O6` chooses one of the two
  processes. `O13` initializes and permits stuttering over inherited state,
  history, and stutter state. `Init` equals `O2`, and `Next` equals `O6`.

The translation maps abstract controls to turn-lock controls. During acquire
stuttering, remaining values 2 and 1 correspond to turn-lock controls "a2" and
"a3". Otherwise, abstract controls "l0", "l1", "cs", and "l2" map to
"a0", "a1", "cs", and "a4". Turn-lock intent flags are derived from the
translated controls. The turn value is `V1`.

## Faults

There are no failures or weak-memory effects. The extra stuttering is behavior
refinement state, not delay, scheduling, or a fault.

## Fairness

No fairness condition is imposed.

## Properties

`O15` extends abstract typing with the history and stutter domains.
`O3` relates an active stutter to the process in the abstract critical
control and constrains `V1` during critical, unlock, and final acquire
stutter states. `O10` is the translated turn-lock behavior.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: none
- Variables: `V1`, `V2`, `V3`, `V4`
- Actions: none
- Operators: `Init`, `Next`, `O1(Sigma, bot, decr)`, `O10`, `O11(A, actionId, context, bot, initVal, decr)`, `O12(A, enabled, actionId, context, bot, initVal, decr)`, `O13`, `O14(Sigma, bot, decr)`, `O15`, `O16(alt_label)`, `O17(self)`, `O18(self, label, stutter)`, `O19(self)`, `O2`, `O20`, `O3`, `O4(A, actionId, context, bot, initVal, decr)`, `O5(A, enabled, actionId, context, bot, initVal, decr)`, `O6`, `O7(A)`, `O8(A)`, `O9(p)`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
