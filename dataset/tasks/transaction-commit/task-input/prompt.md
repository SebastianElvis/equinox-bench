# Failure-free two-phase transaction commit

Write an executable TLA+ specification of the following
transaction-commit protocol.

## Model

A nonempty finite set `RM` contains resource managers. One transaction
manager coordinates one transaction.

## State

`rmState` maps each resource manager to `"working"`, `"prepared"`,
`"committed"`, or `"aborted"`. `tmState` is `"init"`, `"committed"`, or
`"aborted"`. `tmPrepared` is the set of resource managers whose Prepared
messages the transaction manager processed. `msgs` is the set of all messages
ever sent. Initially every resource manager is working, the transaction
manager is in init, and both sets are empty.

## Communication

This is a safety abstraction of message passing. `msgs` is the set of all
messages ever sent, and messages are never removed. Its exact heterogeneous
record schema is:

- `[type |-> "Prepared", rm |-> r]` for each `r \in RM`;
- `[type |-> "Commit"]`; and
- `[type |-> "Abort"]`.

Thus `msgs` is a subset of
`{[type |-> "Prepared", rm |-> r] : r \in RM} \cup
{[type |-> "Commit"], [type |-> "Abort"]}`. A Prepared record has exactly the
fields `type` and `rm`; Commit and Abort records have exactly the field `type`.
The capitalization, quoted tags, field names, and absence of `rm` on Commit
and Abort are part of the observable interface. Receipt is not a separate
state: an action enabled by a message may occur whenever that message is in
`msgs`. Repeated receipt may therefore stutter. Do not add delivery queues,
message loss, failures, stable storage, recovery, timeouts, or retries.

## Transitions

- `RMPrepare(rm)` changes a working resource manager to prepared and adds its
  `Prepared` message.
- `RMChooseToAbort(rm)` changes a working resource manager to aborted. In this
  deliberately simplified model it sends no message.
- `TMRcvPrepared(rm)` is enabled only while the manager is undecided and the
  matching `Prepared` message has already been sent. It adds `rm` to
  `tmPrepared` and changes nothing else.
- `TMCommit` changes an undecided manager to committed and broadcasts
  `Commit`, but only after `tmPrepared = RM`.
- `TMAbort` lets an undecided manager spontaneously abort and broadcast
  `Abort`.
- `RMRcvCommitMsg(rm)` sets `rm` to committed whenever `Commit` is present.
- `RMRcvAbortMsg(rm)` sets `rm` to aborted whenever `Abort` is present.

The last two receive actions intentionally have no explicit local-state
guard. Reachable-state invariants make contradictory updates impossible.

## Faults

The model has no message loss, process failures, stable storage, recovery,
timeouts, or retries.

## Fairness

`Spec` has no fairness requirement. It permits ordinary stuttering.

## Properties

`TypeOK` must check the state types. The behavior must preserve transaction
consistency: no reachable state has one resource manager committed and another
aborted. A manager commits only after all Prepared messages have been sent.

`Spec` is `Init` followed by the stuttering closure of `Next`. The source
module specifies safety only. Do not promise termination, nonblocking
progress, or eventual message handling.

### Abstract contract versus operational protocol

The abstract transaction-commit contract mentions only resource-manager
states and allows a resource manager to decide commit exactly when all have
prepared, or abort while no one has committed. This task is not that contract
alone: it asks for its operational two-phase implementation, with the manager,
its processed-Prepared set, and persistent sent messages observable. It is
also not a crash-recovery version of 2PC.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: none
- Variables: `rmState`, `tmState`, `tmPrepared`, `msgs`
- Actions: `TMRcvPrepared(rm)`, `TMCommit`, `TMAbort`, `RMPrepare(rm)`, `RMChooseToAbort(rm)`, `RMRcvCommitMsg(rm)`, `RMRcvAbortMsg(rm)`
- Operators: `Init`, `Next`, `Spec`, `TypeOK`

## Deliverables

Submit `Solution.tla`, `Solution.cfg`, `submission.json`, and optional local
helper modules. Use direct TLA+.
