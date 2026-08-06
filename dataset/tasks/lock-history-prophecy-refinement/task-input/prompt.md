# Natural-language formalization task

## Model

Augment the supplied two-process abstract lock with a history variable and a
stuttering variable so its atomic acquire behavior refines Peterson's
three-step acquire protocol. Process identities are 1 and 2.

## State

The inherited abstract lock state contains `V3` and `V2`. `V1` remembers
Peterson's turn value. `V4` is either the stuttering module's `O20` sentinel or
a record identifying an `"l1"` acquisition, its process context, and a
remaining value of 1 or 2.

Initially the abstract lock is initialized, `V1` is 1, and `V4` is `O20`.

## Shared-memory interaction

Ordinary noncritical, critical, and unlock actions take one abstract-lock step
without changing history and without post-stuttering. Acquisition uses the
abstract `l1` step followed by two explicit stuttering steps. During the first
of those, history records that Peterson's turn is the other process.

## Transitions

- `O7(A)` performs action `A` without changing `V1`.
- `O17(self)` wraps inherited acquire action `l1(self)` with two post-stutter
  steps. When the stutter record moves to remaining value 1, set `V1` to
  `O9(self)`; otherwise preserve it.
- `O19(self)` combines nonstuttering inherited `l0`, the augmented acquire,
  and nonstuttering inherited `cs` and `l2`.
- `O6` chooses one of the two processes. `O13` initializes and permits
  stuttering over inherited state, history, and stutter state.

The translation maps abstract controls to Peterson controls. During acquire
stuttering, remaining values 2 and 1 correspond to Peterson controls `a2` and
`a3`; otherwise abstract `l0`, `l1`, `cs`, and `l2` map to `a0`, `a1`, `cs`,
and `a4`. Peterson intent flags are derived from the translated controls and
turn is `V1`.

## Faults

There are no failures or weak-memory effects. The extra stuttering is behavior
refinement state, not delay, scheduling, or a fault.

## Fairness

No fairness condition is imposed.

## Properties

`O15` extends abstract typing with the history and stutter domains.
`O3` relates an active stutter to the process in the abstract critical
control and constrains `V1` during critical, unlock, and final acquire
stutter states. `O10` is the translated Peterson behavior.

## Observable Interface

Expose exactly:

- Variables: inherited `V3`, inherited `V2`, `V1`, `V4`
- Actions: `O7(A)`, `O17(self)`, `O19(self)`
- Operators: `O9(p)`, `O2`, `O6`, `O13`, `O15`, `O3`,
  `O18(self, label, stutter)`, `O16(alt_label)`, `O10`

## Deliverables

Write an executable module named `Solution` in direct TLA+. The
supplied `Lock` and `Stuttering` modules may be used locally.
