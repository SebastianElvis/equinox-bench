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

`V4`, `V6`, and `V7` map processes or messages to broadcast requests,
delivered application messages, and causal predecessors. `V11` and `V10` map
processes to network outbox and delivered bags. `V2` and `V3` map processes
to best-effort broadcast and delivered bags. `V5` is chosen initially as any
subset of processes and then remains fixed. `V9` generates identifiers. `V8`
records the identifiers already handled by each process.

Each bag maps each item that it contains to the positive number of copies of
that item. Each item in a `V2`, `V3`, or `V10` bag is a record with exactly
the fields `"mid"` and `"msg"`. The `"mid"` field holds the numeric
identifier. The `"msg"` field holds the application message. Each item in a
`V11` bag is a record with exactly the fields `"rcv"` and `"msg"`. The
`"rcv"` field holds the receiver process. The `"msg"` field holds the
identified record with fields `"mid"` and `"msg"`.

Initially no message has been requested or delivered, every bag is empty, all
messages are available, the next identifier is zero, and no identifier has
been handled.

## Communication

The best-effort layer converts each broadcast bag item into one addressed
network item per process. The correct network fairly transfers traffic only
when both sender and receiver are correct. A separate network action can
transfer traffic when either endpoint is incorrect. A transfer removes one copy
of an addressed item from the outbox bag of the sender. It adds the
identified record in the `"msg"` field of that item to the network-delivered
bag of the process in the `"rcv"` field. Receiving moves one copy of an item
from the network-delivered bag to the best-effort-delivered bag.

## Transitions

`A1(self)` chooses one available message and one process, removes the
message from the available set, adds a broadcast request, and records the
messages already delivered at that process as causal predecessors.

`A5(self)` removes one local request, delivers it locally,
allocates a fresh identifier, records that identifier locally, and sends it to
best-effort broadcast. `A6(self)` takes one item with an unseen identifier
from the local best-effort-delivered bag. It removes one copy of that item,
records the identifier locally, delivers its application message, and
rebroadcasts the same item.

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

`O5` is a record with a natural-number id and application message. `O3` adds a
receiver and an `O5` message. `O4` is the generated process-id set for the
client, the four per-process layers, and the two network processes. `O6`
checks all observable state types. `O8` says a message requested
at a correct process is eventually delivered at every correct process.
`O1` says a message delivered at one correct process is eventually
delivered at every correct process. `O7` applies that guarantee to a message
delivered at any process. `O2` requires every causal predecessor of a
delivered message to be delivered at the same process. The exact config checks only
`O6`, `O1`, and `O8`. The finite scope has two processes and
two messages.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Message`, `Process`
- Variables: `V1`, `V10`, `V11`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1(self)`, `A2`, `A3(self)`, `A4(self)`, `A5(self)`, `A6(self)`, `A7`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
