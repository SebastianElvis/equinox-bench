# Natural-language formalization task

## Model

Model asynchronous verifiable secret sharing over a finite nonempty set
`Nodes`, a distinguished `Dealer` in that set, and a fixed set `Faulty` of
faulty nodes. Let `N` be the number of nodes. Let `F` be the largest natural
number for which `3*F+1` is at most `N`. Require `Faulty` to be a subset of
`Nodes` with size at most `F`.

Let `Fair` be the non-faulty nodes. `QNF` contains all node sets of size
`N-F`, and `QF1` contains all node sets of size `F+1`.

## State

Use the single exact variable `msgs`, a persistent set of message records.
A deal is a Boolean function over `Nodes`: true at a node means that node's
encrypted share is valid. Cryptographic operations are abstracted to this
Boolean validity map.

The message universe contains broadcast-deal messages carrying a deal;
per-recipient delivered-deal messages; `OK`, `READY`, and `OUTPUT` messages
with a source; and `IMPLICATE` and `RECOVER` messages with a source and a
Boolean secret-validity field.

Initially, `msgs` contains every possible `OK`, `READY`, and `OUTPUT` message
from faulty nodes and every possible Boolean form of `IMPLICATE` and `RECOVER`
from faulty nodes. This models arbitrary Byzantine output. Do not start with
an empty message set.

## Communication

Messages are never removed. Reliable broadcast is an abstract subprotocol.
After the dealer supplies a broadcast deal, a correct dealer's deal is
delivered to every fair node and possibly to faulty nodes. For a faulty
dealer, the deal is delivered either to every fair node plus some faulty nodes
or only to an arbitrary subset of faulty nodes. Delivery adds one
recipient-specific `DEAL` message for each selected node.

## Transitions

`Input` adds the dealer's broadcast deal. A fair dealer always supplies the
all-valid deal. A faulty dealer may supply any Boolean deal.

`RBC` performs the abstract reliable-broadcast delivery described above.

`HandleDeal(n)` requires a deal delivered to `n`. If `n`'s share is valid, it
adds `OK` from `n`. Otherwise it adds a true `IMPLICATE` from `n`.

`HandleOK(n)` adds `READY` from `n` after an `N-F` quorum has sent `OK`.
`HandleReadySupport(n)` adds `READY` after an `F+1` quorum has sent `READY`.
`HandleReadyQuorum(n)` adds `OUTPUT` from `n` after an `N-F` quorum has sent
`READY`.

`HandleImplicate(n)` requires an implication and a deal delivered to `n` that
is invalid for the implicating source. It adds a true `RECOVER` message from
`n`.

`HandleRecover(n)` requires an `F+1` quorum of recovery senders. Each sender
must have a `RECOVER` message and must have a valid share in a deal delivered
to `n`. The action adds `OUTPUT` from `n`.

`NodeActions(n)` is the disjunction of the six handle actions. `Next` allows
`Input`, `RBC`, or `NodeActions(n)` for a fair node. Faulty-node outputs are
modeled only by the initial message set.

## Faults

Faulty membership is fixed. Byzantine nodes may claim OK, READY, OUTPUT,
IMPLICATE, or RECOVER arbitrarily through the initial state. The dealer may be
faulty in the general model, although the supplied small configuration uses a
fair dealer and one faulty non-dealer. There are no crashes, recovery of node
membership, message deletion, or explicit cryptographic keys.

## Fairness

Allow stuttering. Apply weak fairness to the disjunction of `Input` and `RBC`.
For each fair node, apply weak fairness to `NodeActions(n)` as a whole. Do not
apply separate fairness to each handle action, and do not apply fairness to
faulty nodes.

## Properties

`TypeOK` says that `msgs` is a subset of the declared message universe.
`AllFairNodesOutput` says every fair node has an OUTPUT message.

`FairDealerAlwaysOK` says that a fair dealer eventually leads all fair nodes
to output. `FairNodesWillReceiveDeals` says that once some delivered deal is
valid for an `N-F` quorum, all fair nodes eventually output.
`FairNodeOutputImpliesAllFair` says that output by one fair node leads all fair
nodes to output.

`ToMuchFaultyDealsMeansNoOutput` preserves the source's exact operator name.
It says that if one delivered deal is invalid for an `F+1` quorum, no fair node
ever outputs.

## Observable Interface

Expose constants `Nodes`, `Dealer`, and `Faulty`; variable `msgs`; and
operators `vars`, `N`, `F`, `QNF`, `QF1`, `Fair`, `Deal`, `Msgs`, `TypeOK`,
`Init`, `Input`, `RBC`, `HandleDeal(n)`, `HandleOK(n)`,
`HandleReadySupport(n)`, `HandleReadyQuorum(n)`, `HandleImplicate(n)`,
`HandleRecover(n)`, `NodeActions(n)`, `Next`, `Fairness`, `Spec`,
`AllFairNodesOutput`, `FairDealerAlwaysOK`, `FairNodesWillReceiveDeals`,
`FairNodeOutputImpliesAllFair`, and `ToMuchFaultyDealsMeansNoOutput`.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Preserve the exact
observable names and action parameters above. You may implement the reliable-
broadcast helper inside the solution or in a local helper module, but its
behavior must match the communication rules above.

## Source record
Grounded in the pinned [executable model](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/acss/WaspACSS.tla),
[reliable-broadcast dependency](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/acss/RBC.tla), and
[TLC configuration](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/acss/WaspACSS_N4F1_DealerFair.cfg).
