# Natural-language formalization task

## Model

Model values `Value`, acceptors `Acceptor`, natural ballots, and intersecting
acceptor sets `Quorum`. Acceptors promise ballots and accept at most one value
per ballot.

## State

`V1[a]` is the greatest ballot promised by acceptor `a`; `V2[a]`
and `V3[a]` record its highest accepted ballot/value; `V4` is a set of
phase records. Initially promises and accepted ballots are -1. Accepted values
use a distinguished absent-value marker outside `Value`, and no message
exists.

## Communication

Messages are persistent set elements: phase-1 prepare, phase-1 promise with
prior accepted data, phase-2 proposal, and phase-2 acceptance.

## Transitions

A phase-one request action takes a ballot and broadcasts a preparation. A
phase-one response action takes an acceptor. It responds to a higher prepare,
raises `V1` for that acceptor, and reports the acceptor's prior vote. A
phase-two proposal action takes a ballot and a value. It requires phase-one
responses from a quorum at that ballot. It must select the value from the
greatest reported accepted ballot, or any value if no value was reported. A
phase-two response action takes an acceptor. It accepts a phase-two proposal
whose ballot is at least the acceptor promise and updates the promise and
accepted state. `Next` chooses any enabled phase action.

## Faults

Message delivery is asynchronous, but persistent message facts are not lost.
No Byzantine acceptor behavior occurs.

## Fairness

The behavior specification has no fairness. `O11` combines protocol behavior
with the source voting abstraction. `O12` requires an eventual nonempty chosen
set under its configured assumptions.

## Properties

The type invariant checks acceptor state and messages. The main invariant
combines typing and agreement. The voting refinement records accepted votes
and chosen values. It requires safe votes, one vote per acceptor and ballot,
and one value per ballot. Checker invariants `O3` through `O6` and `O9`
validate the refinement.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Acceptor`, `Quorum`, `Value`, `a1`, `a2`, `a3`, `v1`, `v2`
- Variables: `V1`, `V2`, `V3`, `V4`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14`, `O15`, `O16`, `O17`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
