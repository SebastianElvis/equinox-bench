# Natural-language formalization task

## Model

Augment the supplied two-process abstract lock with a history variable and a
stuttering variable so its atomic acquire behavior refines Peterson's
three-step acquire protocol. Process identities are 1 and 2.

## State

The inherited abstract lock state contains `pc` and `lock`. `h_turn` remembers
Peterson's turn value. `s` is either the stuttering module's `top` sentinel or
a record identifying an `"l1"` acquisition, its process context, and a
remaining value of 1 or 2.

Initially the abstract lock is initialized, `h_turn` is 1, and `s` is `top`.

## Shared-memory interaction

Ordinary noncritical, critical, and unlock actions take one abstract-lock step
without changing history and without post-stuttering. Acquisition uses the
abstract `l1` step followed by two explicit stuttering steps. During the first
of those, history records that Peterson's turn is the other process.

## Transitions

- `NoHistoryChange(A)` performs action `A` without changing `h_turn`.
- `l1HS(self)` wraps inherited acquire action `l1(self)` with two post-stutter
  steps. When the stutter record moves to remaining value 1, set `h_turn` to
  `Other(self)`; otherwise preserve it.
- `procHS(self)` combines nonstuttering inherited `l0`, the augmented acquire,
  and nonstuttering inherited `cs` and `l2`.
- `NextHS` chooses one of the two processes. `SpecHS` initializes and permits
  stuttering over inherited state, history, and stutter state.

The translation maps abstract controls to Peterson controls. During acquire
stuttering, remaining values 2 and 1 correspond to Peterson controls `a2` and
`a3`; otherwise abstract `l0`, `l1`, `cs`, and `l2` map to `a0`, `a1`, `cs`,
and `a4`. Peterson intent flags are derived from the translated controls and
turn is `h_turn`.

## Faults

There are no failures or weak-memory effects. The extra stuttering is semantic
refinement state, not delay, scheduling, or a fault.

## Fairness

No fairness condition is imposed.

## Properties

`TypeOKHS` extends abstract typing with the history and stutter domains.
`InvHS` relates an active stutter to the process in the abstract critical
control and constrains `h_turn` during critical, unlock, and final acquire
stutter states. `PSpec` is the translated Peterson behavior.

## Observable Interface

Expose exactly:

- Variables: inherited `pc`, inherited `lock`, `h_turn`, `s`
- Actions: `NoHistoryChange(A)`, `l1HS(self)`, `procHS(self)`
- Operators: `Other(p)`, `InitHS`, `NextHS`, `SpecHS`, `TypeOKHS`, `InvHS`,
  `pc_translation(self, label, stutter)`, `c_translation(alt_label)`, `PSpec`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. The
supplied `Lock` and `Stuttering` modules may be used locally.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[history/stuttering lock model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/locks_auxiliary_vars/LockHS.tla),
[abstract lock](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/locks_auxiliary_vars/Lock.tla),
[stuttering support](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/locks_auxiliary_vars/Stuttering.tla),
and [artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/locks_auxiliary_vars/README.md).
