# Natural-language formalization task

## Model

Model the safety behavior of two-phase commit with one transaction manager
and a finite set `RM` of resource managers. Resource managers spontaneously
prepare or abort; the abstraction omits prepare requests from the transaction
manager and abort notifications from resource managers.

## State

`V2` maps each resource manager to `"working"`, `"prepared"`, `"committed"`,
or `"aborted"`. `V4` records the transaction manager as `"init"` (initial),
`"committed"`, or `"aborted"`. `V3`
is the set of resource managers whose prepared notifications the manager has
received. `V1` is the set of all messages ever sent. Initially all resource
managers are working, the transaction manager is initial, `V3` is empty, and
no messages have been sent.

## Communication

Messages are either a prepared notification naming its resource manager, or a
global commit/abort decision. Each message in `V1` is a record. Its field
`"type"` holds the message type. A prepared notification has the fields
`"type"` and `"rm"`: `"type"` is `"Prepared"` and `"rm"` holds the resource
manager that sent it. A commit decision has only the field `"type"`, with the
value `"Commit"`. An abort decision has only the field `"type"`, with the
value `"Abort"`. The message set is append-only. Receipt is not a
separate channel action: a receive transition is enabled whenever the
corresponding message is already in the set. This safety abstraction permits
messages to be ignored or received repeatedly.

## Transitions

- `O3(rm)` makes a working resource manager prepared and adds its prepared
  notification.
- `O2(rm)` makes a working resource manager abort without a message.
- `O8(rm)` records an existing prepared notification while the transaction
  manager is initial.
- `O7` commits the initial transaction manager after it records every resource
  manager, and adds the commit decision.
- `O6` aborts the initial transaction manager and adds the abort decision.
- `O5(rm)` applies an existing commit decision to a resource manager.
  `O4(rm)` applies an existing abort decision.

Each transition preserves all state not explicitly mentioned. `O1` is the
set of prepared-record messages and global decision messages. `O10` is exactly
the disjunction of these transitions. `O9` is the initial predicate. `O11`
starts in `O9`, repeatedly permits `O10`, and permits stuttering.

The candidate `Init` must admit the same initial states as source operator
`O9`; the candidate `Next` must implement the source `O10` transition
relation.

## Faults

No explicit faults or recovery are modeled. Message non-receipt is already
covered by the safety-only, append-only message abstraction.

## Fairness

No fairness or liveness requirements are imposed.

## Properties

`O12` constrains all state to the domains described above. The protocol
must implement the transaction-commit safety abstraction: resource managers
must not decide both ways, and commit is possible only through unanimous
preparation.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `RM`
- Variables: `V1`, `V2`, `V3`, `V4`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O2(rm)`, `O3(rm)`, `O4(rm)`, `O5(rm)`, `O6`, `O7`, `O8(rm)`, `O9`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
