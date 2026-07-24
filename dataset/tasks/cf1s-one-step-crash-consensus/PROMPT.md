# Natural-language formalization task

## Model

Model `N` processes numbered from one through `N`. `T` is the resilience
threshold and `F` is the maximum number of modeled failures. All three
constants are natural numbers. Require `N` to be greater than three times
`T`, `T` to be at least `F`, and `F` to be nonnegative. Each process starts
with binary proposal zero or one.

## State

Use the exact variables `nSnt0`, `nSnt1`, `nSnt0F`, `nSnt1F`, `nFaulty`,
`pc`, `nRcvd0`, and `nRcvd1`. The first two values count proposals sent by
correct processes. The next two values account for proposals associated with
failed processes. `nFaulty` counts failures. `pc` maps each process to a
control status. `nRcvd0` and `nRcvd1` give each process's received counts.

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

`Faulty(i)` is enabled while fewer than `F` processes have failed and `i` is
not already `BYZ`. It marks `i` as `BYZ` and increases `nFaulty`. Preserve the
source counter behavior exactly. From `V0`, increase `nSnt0F` and leave
`nSnt1F` unchanged. From `V1`, require the old `nSnt0F` to equal one more than
the old `nSnt1F`, leave `nSnt0F` at its old value, and do not constrain the
next `nSnt1F` value. This unusual behavior is present in the pinned source and
must not be silently repaired.

`Propose(i)` changes `V0` to `S0` and increases `nSnt0`, or changes `V1` to
`S1` and increases `nSnt1`. `Receive(i)` performs one of the count-based
receive choices described above. `Decide(i)` applies only at `S0` or `S1`
after at least `N - T` total messages have been received. It changes the
status to `D0` or `D1` if that value has at least `N - T` receipts. Otherwise
it changes `S0` to `U0` or `S1` to `U1`.

`Next` existentially chooses a process and one of `Receive`, `Propose`,
`Decide`, or `Faulty`, and also includes the source model's no-change choice.

## Faults

At most `F` processes can take `Faulty`. A failed process is represented by
status `BYZ` and takes no proposal or decision step afterward. The model uses
failed-send counters instead of detailed faulty behavior. It models no
recovery, message loss, or message duplication.

## Fairness

Allow stuttering. `Spec` requires weak fairness for the existential choice of
`Receive`, `Propose`, and `Decide`. Do not impose fairness on `Faulty`.

## Properties

`TypeOK` must type all control states and counters within the source bounds.
`OneStep0_Ltl` says that if all initial proposals are zero, no process later
uses either fallback status or decides one. `OneStep1_Ltl` says that if all
initial proposals are one, the system eventually reaches a state where no
process uses either fallback status or decides zero. Also expose the source
initial states `Init0` and `Init1`.

## Observable Interface

Expose constants `N`, `T`, and `F`; variables `nSnt0`, `nSnt1`, `nSnt0F`,
`nSnt1F`, `nFaulty`, `pc`, `nRcvd0`, and `nRcvd1`; and operators `NTF`,
`Proc`, `Status`, `vars`, `Init`, `Faulty(i)`, `Propose(i)`, `Receive(i)`,
`Decide(i)`, `Next`, `Spec`, `Init0`, `Init1`, `TypeOK`, `OneStep0_Ltl`, and
`OneStep1_Ltl`.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Preserve the exact
observable names and action parameters above. Auxiliary state is allowed.

## Source record
Grounded in the pinned [official executable model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/cf1s-folklore/cf1s_folklore.tla),
[TLC configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/cf1s-folklore/cf1s_folklore.cfg),
and [source documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/cf1s-folklore/README.md).
