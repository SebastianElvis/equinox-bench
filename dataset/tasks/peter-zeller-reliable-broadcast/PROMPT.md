# Natural-language formalization task

## Model

Model reliable broadcast over best-effort broadcast for finite sets `Process`
and `Message`. A client can request any available message to be broadcast by
any process. A reliable-broadcast layer immediately delivers a local request,
assigns a unique numeric identifier, and rebroadcasts it. A process that first
receives an identifier also delivers and rebroadcasts it.

## State

Expose `broadcast`, `delivered`, `happensBefore`, `available_messages`,
`network_outbox`, `network_delivered`, `beb_broadcast`, `beb_delivered`,
`correctProcess`, `max_mid`, and `local_delivered`.

The first three variables record requests, delivered application messages, and
causal predecessors. Four variables are bags for the best-effort and network
layers. `correctProcess` is chosen initially as any subset of processes and
then remains fixed. `max_mid` generates identifiers. `local_delivered` records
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

`client(self)` chooses one available message and one process, removes the
message from the available set, adds a broadcast request, and records the
messages already delivered at that process as causal predecessors.

`do_rb_broadcast(self)` removes one local request, delivers it locally,
allocates a fresh identifier, records that identifier locally, and sends it to
best-effort broadcast. `do_rb_receive(self)` handles one unseen identifier,
delivers its application message, and rebroadcasts it.

`do_beb_broadcast(self)` creates addressed network items for every process.
`do_beb_receive(self)` moves one received network message into the
best-effort-delivered bag. `correct_network` and `network` perform the two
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

`TypeInv` checks all observable state types. `Validity` says a message requested
at a correct process is eventually delivered at every correct process.
`Agreement` says a message delivered at one correct process is eventually
delivered at every correct process. The source also defines
`UniformAgreement` and `CausalDelivery`, but the exact config checks only
`TypeInv`, `Agreement`, and `Validity`. The finite scope has two processes and
two messages.

## Observable Interface

Expose exactly these source names:

- Constants: `Process`, `Message`
- Variables: `broadcast`, `delivered`, `happensBefore`, `available_messages`,
  `network_outbox`, `network_delivered`, `beb_broadcast`, `beb_delivered`,
  `correctProcess`, `max_mid`, `local_delivered`
- State and actions: `Init`, `client`, `do_rb_broadcast`, `do_rb_receive`,
  `do_beb_broadcast`, `do_beb_receive`, `correct_network`, `network`, `Next`,
  `Spec`
- Types and properties: `RbMessage`, `OutboxMessage`, `TypeInv`, `Validity`,
  `Agreement`, `UniformAgreement`, `CausalDelivery`

Keep parameter lists for the actions that take `self`. Do not rename or omit a
listed variable, action, or operator. You may add helpers and auxiliary state.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. It must
support the exact two-process, two-message checker described above.

## Source record
This prompt paraphrases the pinned [model](https://github.com/peterzeller/TLA-broadcast-algorithms/blob/78fc568257491910df9ad35909c989938b094f64/tla/reliable_broadcast.tla),
[config](https://github.com/peterzeller/TLA-broadcast-algorithms/blob/78fc568257491910df9ad35909c989938b094f64/tla/temporary.cfg),
and [protocol notes](https://github.com/peterzeller/TLA-broadcast-algorithms/blob/78fc568257491910df9ad35909c989938b094f64/tla/readme.md).
