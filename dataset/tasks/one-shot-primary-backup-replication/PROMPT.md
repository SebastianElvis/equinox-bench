# Natural-language formalization task

## Model

Model a one-shot primary-backup protocol for a replicated register. There are
three server processes, numbered 1 through 3, and one client, numbered 0. The
client tries to write the fixed value 42. It sends to the lowest-numbered
server that it currently believes is alive.

A server acting as primary sends a synchronization message to the other
servers that remain in its local membership view. The primary completes only
after it has a matching response from every server in that view. Servers and
the client can learn about crashes at different times.

## State

Expose the exact source variables `action`, `nextGUID`, `crashed`, `fifo`,
`servers`, `responses`, `value`, and `clientPrimary`.

`action` records the last transition name. `nextGUID` is the next update
identifier. `crashed` records crash-stop server failures. `fifo` maps every
ordered process pair to a sequence of messages. `servers` maps each process to
its current server-membership view. `responses` stores response records.
`value` stores each process's local register value. `clientPrimary` is 0
before a request, a server identifier during an attempt, and 777 after success.

Messages have fields `nature`, `guid`, and `value`. Response records pair a
message with its source server. The message kinds are sync, response, and
update-history. Use 0 as the null integer and `NullStr` as the null string.

Initially no server is crashed, every channel and response set is empty,
every membership view contains all three servers, every local value is 0, the
next identifier is 0, and the client has no active primary.

## Communication

Each ordered sender-receiver pair has an independent FIFO channel. Sending
appends and receiving removes the channel head. The client sends one
update-history message. A primary sends sync messages. Backups return response
messages. A completing primary returns a response to the client. Messages are
not duplicated or reordered within one channel.

## Transitions

Expose the exact source actions below.

`Fail` crashes one correct server, but only when another correct server
exists. `NotifyFail` lets a correct process, or the client, remove one crashed
server from its local membership view.

`ClientSend` selects the lowest server in the client's view, sends the target
value, and records that server as the active primary. `ClientGiveup` clears an
attempt when the primary has been removed from the client's view. A successful
client does not restart.

`PrimaryBeginUpdate` consumes a client update at a correct server. It allocates
the current update identifier and increments `nextGUID`. It uses the received
value when its local value is null, otherwise it keeps its existing value. It
sends sync messages to the other servers in its view, narrows its view to
servers whose identifiers are at least its own identifier, and records its own
response.

`ReceiveSync` lets a correct backup consume a sync message. If the primary is
still in the backup's view, the backup accepts the value and returns a matching
response. It narrows its view to servers whose identifiers are at least the
primary identifier. If the primary is absent from the view, the backup only
consumes the message.

`ReceiveResponse` consumes a response and stores its message and source.
`PrimaryCompleteUpdate` chooses a stored response for a correct primary. It is
enabled only when matching responses exist from every server in the primary's
current view. It sends that value to the client, removes all responses for the
identifier, and commits the value locally. `ClientSucceed` copies a stored
response value to the client and sets `clientPrimary` to 777.

`Next` is the choice of these nine actions. Each branch sets `action` to the
matching lower-camel-case transition label used by the source.

## Faults

Servers fail by crash-stop, and at least one correct server remains. The
client does not crash. Failure detection can lag and differ between processes.
There is no recovery, Byzantine behavior, corruption, duplication, or timeout
transition.

## Fairness

The source adds no fairness condition. The checker explores finite reachable
states from `Init` through `Next`.

## Properties

`Agreement` applies after client success. Every server must then be crashed or
store the target value, and the client must store the target value. `Inv` is
exactly `Agreement`. The upstream finite checker uses three servers and checks
`Inv` under `Init` and `Next`.

## Observable Interface

Expose exactly these source names:

- Constants and tags: `NullInt`, `NullStr`, `_sync`, `_response`,
  `_updateHist`, `TargetValue`, `SERVERS`, `CLIENT`
- Constructors: `sync(guid, value)`, `response(guid, value)`,
  `updateHist(value)`
- Variables: `action`, `nextGUID`, `crashed`, `fifo`, `servers`, `responses`,
  `value`, `clientPrimary`
- State predicate: `Init`
- Actions: `Fail`, `NotifyFail`, `ReceiveResponse`, `ReceiveSync`,
  `PrimaryBeginUpdate`, `PrimaryCompleteUpdate`, `ClientSend`, `ClientGiveup`,
  `ClientSucceed`, `Next`
- Properties: `Agreement`, `Inv`

Do not rename or omit a listed variable, action, or operator. You may add
helper operators and auxiliary variables.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. It must
support the exact finite checker and agreement invariant described above.

## Source record
This prompt paraphrases the pinned
[model](https://github.com/danwt/demo-primary-backup-replication/blob/6859293ce7c1fcd2df0960323ac0cf3a86f96e1c/spec.tla),
[config](https://github.com/danwt/demo-primary-backup-replication/blob/6859293ce7c1fcd2df0960323ac0cf3a86f96e1c/spec.cfg),
and [README](https://github.com/danwt/demo-primary-backup-replication/blob/6859293ce7c1fcd2df0960323ac0cf3a86f96e1c/README.md).
