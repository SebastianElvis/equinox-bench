# Natural-language formalization task

## Model

Model `N` processes numbered from one through `N`. `T` is the resilience
threshold and `F` is the maximum number of modeled failures. All three
constants are natural numbers. Require `N` to be greater than three times
`T`, `T` to be at least `F`, and `F` to be nonnegative. Each process starts
with binary proposal zero or one.

## State

Use the exact variables `V4`, `V6`, `V5`, `V7`, `V1`,
`V8`, `V2`, and `V3`. The first two values count proposals sent by
correct processes. The next two values account for proposals associated with
failed processes. `V1` counts failures. `V8` maps each process to a
control status. `V2` and `V3` give each process's received counts.

Initially, every control status is independently `V0` or `V1`, every scalar
counter is zero, and every received count is zero. Use the exact status names
`V0`, `V1`, `S0`, `S1`, `D0`, `D1`, `U0`, `U1`, and `BYZ`.

## Communication

Represent communication only with counts. Do not model message identities or
order. A receiver may increase its zero count while it is below the sum of
the correct and failed zero-send counts. Apply the analogous rule to one.
The receive action also has the source model's explicit no-change case when
the local counts equal the correct send counts.

## Transitions

`A2(i)` is enabled while fewer than `F` processes have failed and `i` is
not already `BYZ`. It marks `i` as `BYZ` and increases `V1`. Preserve the
source counter behavior exactly. From `V0`, increase `V5` and leave
`V7` unchanged. From `V1`, require the old `V5` to equal one more than
the old `V7`, leave `V5` at its old value, and do not constrain the
next `V7` value. This unusual behavior is present in the pinned source and
must not be silently repaired.

`A5(i)` changes `V0` to `S0` and increases `V4`, or changes `V1` to
`S1` and increases `V6`. `A6(i)` performs one of the count-based
receive choices described above. `A1(i)` applies only at `S0` or `S1`
after at least `N - T` total messages have been received. It changes the
status to `D0` or `D1` if that value has at least `N - T` receipts. Otherwise
it changes `S0` to `U0` or `S1` to `U1`.

`Next` existentially chooses a process and one of `A6`, `A5`,
`A1`, or `A2`, and also includes the source model's no-change choice.

## Faults

At most `F` processes can take `A2`. A failed process is represented by
status `BYZ` and takes no proposal or decision step afterward. The model uses
failed-send counters instead of detailed faulty behavior. It models no
recovery, message loss, or message duplication.

## Fairness

Allow stuttering. `Spec` requires weak fairness for the existential choice of
`A6`, `A5`, and `A1`. Do not impose fairness on `A2`.

## Properties

`O5` must type all control states and counters within the declared bounds.
`O1` says that if all initial proposals are zero, no process later
uses either fallback status or decides one. `O2` says that if all
initial proposals are one, the system eventually reaches a state where no
process uses either fallback status or decides zero. Also expose the source
initial states `A3` and `A4`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `F`, `N`, `T`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`
- Actions: `A1(i)`, `A2(i)`, `A3`, `A4`, `A5(i)`, `A6(i)`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `O5`, `Spec`

## Deliverables

Write executable `Solution.tla` in direct TLA+. Preserve the exact
observable names and action parameters above. Auxiliary state is allowed.
