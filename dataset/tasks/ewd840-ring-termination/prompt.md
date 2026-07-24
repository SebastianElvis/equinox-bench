# Natural-language formalization task

## Model

Model Dijkstra's synchronous termination-detection algorithm on a nonempty
ring of `N` nodes numbered 0 through `N-1`. The termination token moves from a
node to its predecessor; node 0 initiates each probe round. The application
environment may activate and deactivate nodes independently of the detector.

## State

Record whether each node is active, its color from the exact literal strings
`"white"` and `"black"`, the token position, and the token's value from that
same two-string color domain. Initially all type-correct combinations of node
activity, node colors, and token position are possible, but the token is
`"black"`.

## Communication

The underlying application's messages are abstracted as atomic activations:
an active sender chooses another node and makes it active. The detector token
is passed atomically to the predecessor in the ring.

## Transitions

- Node 0 may initiate a probe only while holding the token and when either
  node 0 or the token is black. It sends a white token to node `N-1` and
  paints itself white.
- A nonzero token holder may pass the token to its predecessor when it is
  inactive, it is black, or the token is black. A black holder stains the
  token black; otherwise the token keeps its color. The holder becomes white.
- Any active node may send an application message to another node, atomically
  activating the receiver. A send from a lower-numbered node to a
  higher-numbered node paints the sender black; other sends preserve its
  color.
- Any active node may become inactive.

`Next` is the disjunction of detector-controlled and environment-controlled
steps. Stuttering is allowed by the behavior specification.

## Faults

There are no crashes, message loss, or Byzantine behavior. The model abstracts
the application rather than treating deactivation as a fault.

## Fairness

Require weak fairness only for the detector-controlled token actions. Do not
impose fairness on application sends or deactivations.

## Properties

`TypeOK` gives the state domains. Termination means every node is inactive.
Termination is detected exactly when node 0 is inactive and white while
holding a white token. `TerminationDetection` requires detected termination
to imply actual termination. `Liveness` requires actual termination to lead
eventually to detected termination.

The source invariant `Inv` is a three-way disjunction. It holds when at least
one of these statements is true: every node whose number is greater than the
current token position is inactive; some node from 0 through the current token
position is `"black"`; or the token itself is `"black"`. Its role is the
algorithm's inductive safety invariant.

`TDSpec` is the source's refinement behavior obtained by instantiating the
pinned synchronous termination-detection specification. The abstract
`active` state maps directly to this algorithm's `active` state. The abstract
Boolean `terminationDetected` maps to the derived condition that node 0 is
inactive and `"white"` while a `"white"` token is at node 0. Under that
mapping, `TDSpec` includes the abstract initial states; abstract node
termination, wakeup, and explicit detection steps with stuttering; and weak
fairness of abstract detection. It is a behavior/refinement property, not an
additional state invariant.

## Observable Interface

Expose the following names exactly:

- Constant: `N`
- Variables: `active`, `color`, `tpos`, `tcolor`
- Actions/combinators: nullary `InitiateProbe`, `PassToken(i)`, nullary
  `System`, `SendMsg(i)`, `Deactivate(i)`, nullary `Environment`
- Required operators: `Init`, `Next`, `Spec`, `TypeOK`,
  `TerminationDetection`, `Liveness`, `Inv`, `TDSpec`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. It may
introduce helpers and auxiliary state, but the required observable state and
operators must retain the behavior above.

## Source record
This prompt paraphrases the transition and property comments in the pinned
[EWD 840 module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd840/EWD840.tla)
and its
[README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd840/README.md).
