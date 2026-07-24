# Natural-language formalization task

## Model

Model the RFC 3506 lifecycle of every voucher in finite set `V`. Voucher
identity and tuple contents are abstracted away; only issue, transfer,
redemption, and cancellation status is modeled.

## State

`vState[v]` is one of phantom, valid, redeemed, or cancelled.
`vlcState[v]` is the associated lifecycle control state: init, working, or
done. Phantom represents a voucher that has not yet been issued.

Initially every voucher is phantom and every lifecycle machine is at init.

## Communication

There are no explicit messages or shared-resource conflicts. Actions on
different vouchers may interleave independently.

## Transitions

- `Issue(v)` is the one-way transition from phantom/init to valid/working.
- `Transfer(v)` is enabled for a valid voucher and preserves both observable
  states, allowing arbitrarily many transfers without modeling ownership.
- `Redeem(v)` changes valid/working to redeemed/done.
- `Cancel(v)` changes valid/working to cancelled/done.
- `VNext` chooses one voucher and one enabled lifecycle action. Redeemed and
  cancelled vouchers have no outgoing nonstuttering lifecycle action.

The candidate `Init` must admit the same initial states as source operator
`VInit`; the candidate `Next` must implement the source `VNext` transition
relation.

## Faults

There are no failures, rollback, voucher resurrection, or duplicate issue.
Transfer does not alter lifecycle status.

## Fairness

`VSpec` permits stuttering and imposes no fairness or completion guarantee.

## Properties

`VTypeOK` restricts both state maps to their declared values. `VConsistent`
relates init only to phantom, working only to valid, and done only to redeemed
or cancelled.

## Observable Interface

- Constant: `V`
- Variables: `vState, vlcState`
- Required actions: `Issue(v), Transfer(v), Redeem(v), Cancel(v)`
- Candidate semantic entry points: `Init`, `Next`
- Required source-compatible operators: `VTypeOK, VInit, VNext, VConsistent, VSpec`

Names and parameter order are exact. Auxiliary helper operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
Grounded in the pinned TLA+ Examples
[voucher lifecycle module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byihive/VoucherLifeCycle.tla),
[artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byihive/README.md),
and [RFC 3506](https://www.rfc-editor.org/rfc/rfc3506).
