# Natural-language formalization task

## Model

Model the safety behavior of two-phase commit with one transaction manager
and a finite set `RM` of resource managers. Resource managers spontaneously
prepare or abort; the abstraction omits prepare requests from the transaction
manager and abort notifications from resource managers.

## State

For each resource manager, record one of working, prepared, committed, or
aborted. Record the transaction manager as initial, committed, or aborted;
the set of resource managers whose prepared notifications the manager has
received; and the set of all messages ever sent. Initially all resource
managers are working, the transaction manager is initial, the received-
prepared set is empty, and no messages have been sent.

## Communication

Messages are either a prepared notification naming its resource manager, or a
global commit/abort decision. The message set is append-only. Receipt is not a
separate channel action: a receive transition is enabled whenever the
corresponding message is already in the set. This safety abstraction permits
messages to be ignored or received repeatedly.

## Transitions

- A working resource manager may become prepared and add its prepared
  notification.
- A working resource manager may spontaneously become aborted without
  sending a message.
- While the transaction manager is initial, it may record a resource
  manager's prepared notification.
- Once it has recorded every resource manager as prepared, the transaction
  manager may commit and add the commit decision.
- While still initial, the transaction manager may instead abort
  spontaneously and add the abort decision.
- A resource manager may become committed after a commit decision exists, or
  aborted after an abort decision exists.

Each transition preserves all state not explicitly mentioned. `TPNext` is
exactly the disjunction of these transitions; the behavior permits
stuttering.

The candidate `Init` must admit the same initial states as source operator
`TPInit`; the candidate `Next` must implement the source `TPNext` transition
relation.

## Faults

No explicit faults or recovery are modeled. Message non-receipt is already
covered by the safety-only, append-only message abstraction.

## Fairness

No fairness or liveness requirements are imposed.

## Properties

`TPTypeOK` constrains all state to the domains described above. The protocol
must implement the transaction-commit safety abstraction: resource managers
must not decide both ways, and commit is possible only through unanimous
preparation.

## Observable Interface

Expose the following names exactly:

- Constant: `RM`
- Variables: `rmState`, `tmState`, `tmPrepared`, `msgs`
- Candidate semantic entry points: `Init`, `Next`
- Required source-compatible operators: `TPInit`, `TPNext`, `TPSpec`, `TPTypeOK`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. It may
introduce helpers and auxiliary state, but the required observable state and
operators must retain the behavior above.

## Source record
This prompt paraphrases the complete prose and action comments in the pinned
[TwoPhase module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/transaction_commit/TwoPhase.tla),
from Gray and Lamport's
[transaction-commit artifact](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/transaction_commit).
