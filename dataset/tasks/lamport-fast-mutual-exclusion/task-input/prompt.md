# Natural-language formalization task

## Model

Model Lamport's 1978 distributed mutual-exclusion protocol for `N` processes
using pairwise FIFO channels. `maxClock` bounds local clocks for model checking.

## State

`V2` is each process's positive logical clock. `V5[p][q]` is the timestamp
of q's request known by p, or zero. `V1[p]` is the set acknowledging p's
request. `V4[p][q]` is the FIFO message sequence from p to q. `V3` is
the set in the critical section. Initially clocks are 1 and all other state is
empty or zero.

## Communication

Messages are timestamped requests, acknowledgements, or releases. Broadcast
appends to every outgoing channel except the sender's self-channel. Receiving
always removes the channel head.

## Transitions

A request step requires no current local request and records the process's
current clock as its own request. It broadcasts the request and initializes
acknowledgements with that process. A
request-receive step consumes a peer's request and stores its timestamp. It
advances the receiver's clock above both values and sends an acknowledgement.
An acknowledgement-receive step consumes the acknowledgement and records its
sender. An entry step requires all acknowledgements and priority over every
peer. It uses the known timestamps with process-id tie-breaking. An exit step
leaves the critical section, broadcasts a release, and clears the process's
local request and acknowledgement set. A release-receive step consumes a
peer's release and forgets that peer's request.

## Faults

There are no crashes, loss, duplication, reordering within a channel, or
Byzantine behavior. Scheduling and inter-channel delivery are asynchronous.

## Fairness

No fairness condition is imposed.

## Properties

The type invariant checks all domains. The clock constraint bounds clocks.
The network constraint bounds every channel length by three. The
mutual-exclusion invariant requires the critical set to contain at most one
process. `O1` is `0..MaxNat` and replaces the natural-number set in the finite
configuration.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `MaxNat`, `N`, `maxClock`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`
- Actions: none
- Operators: `Init`, `Next`, `O1`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
