# Evidence-based completion with a standby coordinator

## Model

`Worker` is a finite nonempty set of model values. `AllowWorkerFailure` and
`AllowPrimaryFailure` are members of `BOOLEAN`. A primary coordinator makes the
initial decision and a standby coordinator can reconstruct a decision that
became hidden.

Each worker is in exactly one of these states:

- `ready`: it has not supplied positive or negative evidence;
- `certified`: it supplied positive evidence and awaits a decision;
- `finalized`: it applied the positive decision;
- `cancelled`: it supplied or applied the negative decision;
- `unavailable`: it failed before reaching a decision.

The coordinator decision is `open`, `finalize`, `cancel`, or `obscured`.
Worker states and any applied worker decision remain visible to the standby.

## State

Expose exactly these observable variables and types:

| Variable | Exact TLA+ type |
|---|---|
| `workerState` | `[Worker -> {"ready", "certified", "finalized", "cancelled", "unavailable"}]` |
| `managerState` | `{"open", "finalize", "cancel", "obscured"}` |

Auxiliary state is allowed but is not part of the observable behavior.

## Communication

Communication is abstracted as reads of the observable states. There are no
channels, clocks, retransmission bounds, or Byzantine behavior.

## Transitions

Expose the following parameterized actions.

- `Certify(w)`: a ready worker records positive evidence.
- `LocalCancel(w)`: a ready worker records negative evidence by cancelling.
- `Stop(w)`: if worker failure is enabled and no worker is already
  unavailable, a ready or certified worker becomes unavailable.
- `PrimaryFinalize`: while the decision is open, the primary records
  `finalize` only when every worker is certified.
- `PrimaryCancel`: while the decision is open, the primary records `cancel`
  only after some worker is cancelled or unavailable, and only if no worker
  is finalized.
- `Obscure`: if primary failure is enabled, a visible `finalize` or `cancel`
  decision becomes `obscured`. Worker states do not change.
- `StandbyFinalize`: while the decision is obscured, the standby records
  `finalize` if every worker is certified or at least one worker is already
  finalized.
- `StandbyCancel`: while the decision is obscured, the standby records
  `cancel` if some worker is cancelled or unavailable and no worker is
  finalized.
- `ApplyFinalize(w)`: a ready or certified worker may become finalized when
  the visible coordinator decision is `finalize`.
- `ApplyCancel(w)`: a ready or certified worker may become cancelled when the
  visible coordinator decision is `cancel`.

No action may change a worker that is already finalized, cancelled, or
unavailable. Actions must reject arguments outside their declared domains.
Stuttering is admitted by the temporal specification, not as an extra named
action.

## Faults

At most one worker may become unavailable, and only when
`AllowWorkerFailure` is true. The primary decision may become obscured only
when `AllowPrimaryFailure` is true and only after it recorded a decision.
There is no recovery, standby failure, or loss of worker evidence.

## Fairness

Use weak fairness so that every worker eventually leaves `ready` or
`certified` when one of its worker transitions remains enabled. Also apply
weak fairness to primary progress, obscuring a decision when enabled, and
standby progress. Fairness does not require an optional failure to occur.

## Properties

`TypeOK` states the exact observable variable types, asserts that `Worker` is
finite and nonempty, asserts that both failure constants are Boolean, and
checks any auxiliary types.
`Safety` must imply that finalized and cancelled outcomes never coexist.
Decision actions must enforce the evidence requirements at the moment they
occur; later worker failure does not retroactively invalidate a decision.
`Liveness` states that every worker eventually
reaches `finalized`, `cancelled`, or `unavailable`, and the manager eventually
leaves `open` and `obscured`.

## Observable Interface

Required operators are `Init`, `Next`, `Spec`, `TypeOK`, `Safety`,
`Liveness`, and `StateConstraint`. Required variables and actions must retain
the exact names and signatures specified above.

## Deliverables

Submit `Solution.tla`, `Solution.cfg`, and `submission.json`. Direct TLA+ and
PlusCal are both allowed.
