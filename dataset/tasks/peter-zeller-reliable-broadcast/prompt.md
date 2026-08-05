# Natural-language formalization task

## Model

Model reliable broadcast over best-effort broadcast for finite sets `Process`
and `Message`. A client can request any available message to be broadcast by
any process. A reliable-broadcast layer immediately delivers a local request,
assigns a unique numeric identifier, and rebroadcasts it. A process that first
receives an identifier also delivers and rebroadcasts it.

## State

Expose `V4`, `V6`, `V7`, `V1`,
`V11`, `V10`, `V2`, `V3`,
`V5`, `V9`, and `V8`.

The first three variables record requests, delivered application messages, and
causal predecessors. Four variables are bags for the best-effort and network
layers. `V5` is chosen initially as any subset of processes and
then remains fixed. `V9` generates identifiers. `V8` records
the identifiers already handled by each process.

Initially no message has been requested or delivered, every bag is empty, all
messages are available, the next identifier is zero, and no identifier has
been handled.

## Communication

The best-effort layer converts each broadcast bag item into one addressed
network item per process. The correct network fairly transfers traffic only
when both sender and receiver are correct. A separate network action can
transfer traffic when either endpoint is incorrect. Receiving moves an item
from the network-delivered bag to the best-effort-delivered bag.

## Transitions

`A1(self)` chooses one available message and one process, removes the
message from the available set, adds a broadcast request, and records the
messages already delivered at that process as causal predecessors.

`A5(self)` removes one local request, delivers it locally,
allocates a fresh identifier, records that identifier locally, and sends it to
best-effort broadcast. `A6(self)` handles one unseen identifier,
delivers its application message, and rebroadcasts it.

`A3(self)` creates addressed network items for every process.
`A4(self)` moves one received network message into the
best-effort-delivered bag. `A2` and `A7` perform the two
network cases described above. `Next` is the choice of all these actions.

## Faults

Correctness is a fixed subset chosen in the initial state. Traffic between two
correct processes is subject to weak fairness. Traffic with an incorrect
endpoint has no fairness guarantee. The model does not add authentication,
equivocation, process recovery, or changing membership.

## Fairness

`Spec` uses weak fairness for reliable-broadcast send and receive at every
process, best-effort send and receive at every process, and the correct-network
action. The client and incorrect-network action are not fair.

## Properties

`O6` checks all observable state types. `O8` says a message requested
at a correct process is eventually delivered at every correct process.
`O1` says a message delivered at one correct process is eventually
delivered at every correct process. The source also defines
`O7` and `O2`, but the exact config checks only
`O6`, `O1`, and `O8`. The finite scope has two processes and
two messages.

## Observable Interface

Expose exactly these source names:

- Constants: `Process`, `Message`
- Variables: `V4`, `V6`, `V7`, `V1`,
  `V11`, `V10`, `V2`, `V3`,
  `V5`, `V9`, `V8`
- State and actions: `Init`, `A1`, `A5`, `A6`,
  `A3`, `A4`, `A2`, `A7`, `Next`,
  `Spec`
- Types and properties: `O5`, `O3`, `O6`, `O8`,
  `O1`, `O7`, `O2`

Keep parameter lists for the actions that take `self`. Do not rename or omit a
listed variable, action, or operator. You may add helpers and auxiliary state.

## Deliverables

Write an executable module named `Solution` in direct TLA+. It must
support the exact two-process, two-message checker described above.
