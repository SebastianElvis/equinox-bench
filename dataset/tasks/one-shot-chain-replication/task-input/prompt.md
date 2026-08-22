# Natural-language formalization task

## Model

Model a one-shot chain-replication protocol. There are three servers numbered
1 through 3 and one client numbered 0. The client tries to write the fixed
value 42. Servers fail by crash-stop. Each process has its own current view of
the server chain.

## State

Expose `action`, `crashed`, `fifo`, `servers`, `response`, `value`, and
`retries`. `action` records the last transition. `crashed` records server
failures. `fifo` maps each ordered process pair to a message sequence.
`servers` maps each process to its local chain view. `response` is the value
returned by the tail. `value` maps each process to its local value. `retries`
counts client attempts.

A message contains a `nature` field and a `value` field. The message kinds are
sync and update-history. Initially, no server has failed, all channels are
empty, every process sees all three servers, the response and all local values
are null, and the retry count is zero.

## Communication

Every ordered process pair has a FIFO channel. Sending appends a message and
receiving removes the head. An update enters at the lowest server in the
client's current view. A sync value moves toward lower-numbered successors in
the current chain view until the tail stores the response.

## Transitions

`Fail` crashes one live server only when another live server remains.
`NotifyFail` lets a live server or the client remove one known failed server
from its local view.

`ClientSend` sends the target value to the lowest server in the client's view.
It is limited to fewer attempts than the number of servers. `ReceiveUpdateHist`
lets a live server consume a client request, narrow its chain view, store the
value, and either forward a sync message or set the response if it is already
the tail.

`ReceiveSync` lets a live server consume a sync message. It updates its chain
view. If the sender is its predecessor, it stores the value and either forwards
the message to its successor or sets the response when it is the tail.
`ClientSucceed` copies a non-null response to the client.

`Next` is the choice of these six actions. Each branch sets `action` to the
matching lower-camel-case label used by the source.

## Faults

Servers are crash-stop and at least one server remains live. Failure knowledge
can differ between processes. The client does not fail. There is no recovery,
message duplication, Byzantine behavior, or message reordering inside one
channel.

## Fairness

The source has no fairness condition. The exact checker explores finite states
from `Init` through `Next` and disables deadlock checking.

## Properties

`Agreement` applies after the client obtains a non-null value. At that point,
every server is either crashed or stores 42, and the client stores 42. `Inv` is
the same property. The exact config checks `Inv`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: none
- Variables: `action`, `crashed`, `fifo`, `response`, `retries`, `servers`, `value`
- Actions: `ClientSucceed`, `Fail`, `NotifyFail`, `ReceiveSync`, `ReceiveUpdateHist`
- Operators: `Agreement`, `CLIENT`, `ClientSend`, `Init`, `Inv`, `Max(S)`, `Min(S)`, `Next`, `NullInt`, `NullStr`, `Pred(servers_, p)`, `SERVERS`, `Sanity0`, `Sanity1`, `Sanity2`, `Sanity3`, `Sanity4`, `Sanity5`, `Sanity6`, `Sanity7`, `Sanity8`, `Succ(servers_, p)`, `TARGET_VALUE`, `_sync`, `_updateHist`, `sync(value)`, `updateHist(value)`

## Deliverables

Write an executable module named `Solution` in direct TLA+. It must
support the exact finite checker and invariant described above.
