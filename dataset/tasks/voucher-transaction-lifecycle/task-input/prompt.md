# Natural-language formalization task

## Model

Model the RFC 3506 lifecycle of every voucher in finite set `V`. Voucher
identity and tuple contents are abstracted away; only issue, transfer,
redemption, and cancellation status is modeled.

## State

`V1[v]` is one of phantom, valid, redeemed, or cancelled.
`V2[v]` is the associated lifecycle control state: init, working, or
done. Phantom represents a voucher that has not yet been issued.

Initially every voucher is phantom and every lifecycle machine is at init.

## Communication

There are no explicit messages or shared-resource conflicts. Actions on
different vouchers may interleave independently.

## Transitions

- `O2(v)` is the one-way transition from phantom/init to valid/working.
- `O4(v)` is enabled for a valid voucher and preserves both observable
  states, allowing arbitrarily many transfers without modeling ownership.
- `O3(v)` changes valid/working to redeemed/done.
- `O1(v)` changes valid/working to cancelled/done.
- `O7` chooses one voucher and one enabled lifecycle action. Redeemed and
  cancelled vouchers have no outgoing nonstuttering lifecycle action.

The candidate `Init` must admit the same initial states as source operator
`O6`; the candidate `Next` must implement the source `O7` transition
relation.

## Faults

There are no failures, rollback, voucher resurrection, or duplicate issue.
Transfer does not alter lifecycle status.

## Fairness

`O8` permits stuttering and imposes no fairness or completion guarantee.

## Properties

`O9` restricts both state maps to their declared values. `O5`
relates init only to phantom, working only to valid, and done only to redeemed
or cancelled.

## Observable Interface

- Constant: `V`
- Variables: `V1, V2`
- Required actions: none
- Candidate behavior entry points: `Init`, `Next`
- Required source-compatible operators: `O1(v), O2(v), O3(v), O4(v), O5, O6, O7, O8, O9`

Names and parameter order are exact. Auxiliary helper operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+.
