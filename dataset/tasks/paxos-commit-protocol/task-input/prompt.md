# Natural-language formalization task

## Model

Model the safety behavior of an atomic commit protocol that uses consensus.
There is a finite set `RM` of resource managers, a finite set `Acceptor`, a
family `Majority` of acceptor subsets such that every two majorities
intersect, and a finite set `Ballot` of natural-number ballots containing
zero. Run one ballot-based single-value consensus instance per resource
manager. Leader selection is abstracted away, so actions of any process that
believes itself leader may occur.

## State

`V3` maps each resource manager to one of the strings `"working"`,
`"prepared"`, `"committed"`, or `"aborted"`. Each string names the resource
manager state of the same name.

`V1` maps each instance (a resource manager) to a function from each acceptor
to a record with exactly the fields `"mbal"`, `"bal"`, and `"val"`. The
`"mbal"` field holds the highest ballot that the acceptor promised. The
`"bal"` field holds the accepted ballot, or -1 when the acceptor accepted no
ballot. The `"val"` field holds the accepted value: `"prepared"`,
`"aborted"`, or `"none"` when the acceptor accepted no value.

`V2` is the append-only set of all protocol and decision messages. Initially
resource managers are `"working"`; every `"mbal"` is 0; every `"bal"` is -1
with `"val"` equal to `"none"`; and no message has been sent.

## Communication

Messages comprise phase-1 request and response records, phase-2 request and
response records, and global commit/abort announcements. A broadcast message
has one representative in the append-only message set. Receipt is implicit:
an action is enabled when the messages it needs already exist. Leader identity
and explicit destinations are not modeled.

Each message in `V2` is a record. Its `"type"` field holds the message kind.
In each phase message, the `"ins"` field holds the instance, that is, the
resource manager.

- A phase-1 request has exactly the fields `"type"`, `"ins"`, and `"bal"`.
  Its `"type"` is `"phase1a"`. The `"bal"` field holds the requested ballot.
- A phase-1 response has exactly the fields `"type"`, `"ins"`, `"mbal"`,
  `"bal"`, `"val"`, and `"acc"`. Its `"type"` is `"phase1b"`. The `"mbal"`
  field holds the ballot of the phase-1 request. The `"bal"` and `"val"`
  fields hold the accepted ballot and value of the acceptor before the
  response. The `"acc"` field holds the responding acceptor.
- A phase-2 request has exactly the fields `"type"`, `"ins"`, `"bal"`, and
  `"val"`. Its `"type"` is `"phase2a"`. The `"bal"` field holds its ballot,
  and the `"val"` field holds the proposed value, `"prepared"` or
  `"aborted"`.
- A phase-2 response has exactly the fields `"type"`, `"ins"`, `"bal"`,
  `"val"`, and `"acc"`. Its `"type"` is `"phase2b"`. The `"bal"` and `"val"`
  fields hold the ballot and value that the acceptor accepted. The `"acc"`
  field holds the accepting acceptor.
- A commit announcement is the record with only the field `"type"` equal to
  `"Commit"`. An abort announcement is the record with only the field
  `"type"` equal to `"Abort"`.

## Transitions

- `O13(rm)` lets a working resource manager prepare, send ballot-0 phase 2a with value
  prepared, and become prepared; or abort, send ballot-0 phase 2a with value
  aborted, and become aborted through `O12(rm)`.
- `O15(rm)` and `O14(rm)` apply existing commit and abort announcements.
- `O8(bal, rm)` sends a phase-1 request. `O5` calls it only for a nonzero
  ballot in `Ballot`.
- In `O9(acc)`, an acceptor receiving a phase-1 request above its current promise raises
  its promise and responds with its previously accepted ballot and value.
- In `O10(bal, rm)`, a leader may send at most one phase-2 request for a given ballot and
  instance after collecting phase-1 responses for that ballot from every
  member of some majority. It must use the value associated with the highest
  accepted ballot in those responses; if none reports an accepted ballot, it
  proposes aborted.
- In `O11(acc)`, an acceptor may process a phase-2 request whose ballot is at least its
  promise, updating both promise and accepted ballot/value and sending a
  phase-2 response.
- `O1` lets a leader announce commit when every resource-manager instance has a
  majority of matching phase-2 responses choosing prepared. It announces
  abort when at least one instance has a majority choosing aborted.

`O2(S)` returns -1 for an empty set and its maximum otherwise. `O3` is the set
of valid messages. `O16(m)` adds `m` to `V2`. `O4` is the initial predicate.
`O5` is exactly the disjunction of these actions. `O6` starts in `O4`, permits
`O5`, and permits stuttering.

## Faults

There is no explicit crash or recovery state. Competing leaders and delayed
or ignored messages are represented by unrestricted leader actions and the
append-only safety abstraction.

## Fairness

No fairness or liveness property is imposed.

## Properties

`O7` gives the state and message domains. The behavior must refine
transaction-commit safety: commit requires every resource manager's instance
to choose prepared, while a chosen aborted value permits abort; resource
managers must not reach inconsistent final outcomes.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Acceptor`, `Ballot`, `Majority`, `RM`
- Variables: `V1`, `V2`, `V3`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O10(bal, rm)`, `O11(acc)`, `O12(rm)`, `O13(rm)`, `O14(rm)`, `O15(rm)`, `O16(m)`, `O2(S)`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8(bal, rm)`, `O9(acc)`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
