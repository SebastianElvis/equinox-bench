# Natural-language formalization task

## Model

Model the safety behavior of Paxos Commit. There is a finite set `RM` of
resource managers, a finite set `Acceptor`, a family `Majority` of acceptor
subsets such that every two majorities intersect, and a finite set `Ballot` of
natural-number ballots containing zero. Run one Paxos instance per resource
manager. Leader selection is abstracted away, so actions of any process that
believes itself leader may occur.

## State

For each resource manager, record working, prepared, committed, or aborted.
For each instance and acceptor, record the highest ballot promised, the
accepted ballot (or -1), and the accepted value (prepared, aborted, or none).
Record the append-only set of all protocol and decision messages. Initially
resource managers are working; every promise is ballot 0; every accepted
ballot is -1 with value none; and no message has been sent.

## Communication

Messages comprise phase-1 request and response records, phase-2 request and
response records, and global commit/abort announcements. A broadcast message
has one representative in the append-only message set. Receipt is implicit:
an action is enabled when the messages it needs already exist. Leader identity
and explicit destinations are not modeled.

## Transitions

- A working resource manager may prepare, send ballot-0 phase 2a with value
  prepared, and become prepared; or abort, send ballot-0 phase 2a with value
  aborted, and become aborted.
- A resource manager adopts committed or aborted after the corresponding
  global announcement exists.
- For any nonzero ballot and instance, a leader may send a phase-1 request.
- An acceptor receiving a phase-1 request above its current promise raises
  its promise and responds with its previously accepted ballot and value.
- A leader may send at most one phase-2 request for a given ballot and
  instance after collecting phase-1 responses for that ballot from every
  member of some majority. It must use the value associated with the highest
  accepted ballot in those responses; if none reports an accepted ballot, it
  proposes aborted.
- An acceptor may process a phase-2 request whose ballot is at least its
  promise, updating both promise and accepted ballot/value and sending a
  phase-2 response.
- A leader announces commit when every resource-manager instance has a
  majority of matching phase-2 responses choosing prepared. It announces
  abort when at least one instance has a majority choosing aborted.

`O5` is exactly the disjunction of these actions, and the behavior permits
stuttering.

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

Write an executable module named `Solution` in direct TLA+. It may
introduce helpers and auxiliary state, but the required observable state and
operators must retain the behavior above.
