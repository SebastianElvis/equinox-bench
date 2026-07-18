# Curator Fact Sheet

## Source-faithful core

- `tokens` is the source global record-count vector.
- `pending[n]` is the node-local temporary delta.
- `pipe[src][dst]` is the reliable completely ordered update queue.
- `estimate[dst]` is the receiver's delayed global occupancy view.
- `Execute`, the two announcement actions, and `Deliver` correspond to the
  source operation, send-update, and receive-update actions.

## Essential discriminators

1. A consume-produce delta is recorded both globally and locally.
2. Positive production must leave the pending delta before negative
   consumption can be announced.
3. Broadcast reaches all receivers through distinct FIFO channels.
4. Only a destination estimate changes on delivery.
5. Every receiver satisfies the exact information-in-transit accounting
   identity.
6. A locally vacant low prefix implies actual low-prefix vacancy.

## Progress and faults

The source assumes reliable completely ordered channels and no failures. Weak
fairness is added for the finite benchmark's enabled computation,
announcement, and delivery actions so all information eventually drains.
