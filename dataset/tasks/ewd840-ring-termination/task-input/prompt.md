# Natural-language formalization task

## Model

Model Dijkstra's synchronous termination-detection algorithm on a nonempty
ring of `N` nodes numbered 0 through `N-1`. The termination token moves from a
node to its predecessor; node 0 initiates each probe round. The application
environment may activate and deactivate nodes independently of the detector.

## State

`V1` maps each node to its activity Boolean. `V2` maps each node to
`"white"` or `"black"`. `V3` is the token position, and `V4` is the token
color. Initially, activity, node colors, and token position are arbitrary in
their domains, and the token is black.

## Communication

The underlying application's messages are abstracted as atomic activations:
an active sender chooses another node and makes it active. The detector token
is passed atomically to the predecessor in the ring.

## Transitions

- `A3` lets node 0 initiate a probe only while holding the token and when either
  node 0 or the token is black. It sends a white token to node `N-1` and
  paints itself white.
- `A4(i)` lets a nonzero token holder pass the token to its predecessor when it is
  inactive, it is black, or the token is black. A black holder stains the
  token black; otherwise the token keeps its color. The holder becomes white.
- `A5(i)` lets active node `i` send an application message to another node, atomically
  activating the receiver. A send from a lower-numbered node to a
  higher-numbered node paints the sender black; other sends preserve its
  color.
- `A1(i)` lets any active node become inactive.

`A6` combines `A3` and `A4`. `A2` combines `A5` and `A1`. `Next` combines
`A6` and `A2`. Stuttering is allowed by the behavior specification.

## Faults

There are no crashes, message loss, or Byzantine behavior. The model abstracts
the application rather than treating deactivation as a fault.

## Fairness

Require weak fairness only for the detector-controlled token actions. Do not
impose fairness on application sends or deactivations.

## Properties

`O13` gives the state domains. Termination means every node is inactive.
Termination is detected exactly when node 0 is inactive and white while
holding a white token. `O11` requires detected termination
to imply actual termination. `O6` requires actual termination to lead
eventually to detected termination.

The source invariant `O5` is a three-way disjunction. It holds when at least
one of these statements is true: every node whose number is greater than the
current token position is inactive; some node from 0 through the current token
position is `"black"`; or the token itself is `"black"`. Its role is the
algorithm's inductive safety invariant.

`O10` is the source's refinement behavior obtained by instantiating the
pinned synchronous termination-detection specification. The abstract
`V1` state maps directly to this algorithm's `V1` state. The abstract
Boolean `O15` maps to the derived condition that node 0 is
inactive and `"white"` while a `"white"` token is at node 0. Under that
mapping, `O10` includes the abstract initial states; abstract node
termination, wakeup, and explicit detection steps with stuttering; and weak
fairness of abstract detection. It is a behavior/refinement property, not an
additional state invariant.

`O3` is `{ "white", "black" }`, and `O8` is `0..N-1`. `O14` says all nodes
are inactive. `O12` says the token is black. `O7` says node colors never
change. `O4` says repeated inactivity of every node leads to detection. `O2`
starts from `O13 /\ O5` and then permits `Next` and stuttering. `O9` replaces
token fairness with weak fairness of all `Next`. `O1` says that eventual
permanent absence of sends leads to all nodes becoming inactive.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `N`
- Variables: `V1`, `V2`, `V3`, `V4`
- Actions: `A1(i)`, `A2`, `A3`, `A4(i)`, `A5(i)`, `A6`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14`, `O15`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
