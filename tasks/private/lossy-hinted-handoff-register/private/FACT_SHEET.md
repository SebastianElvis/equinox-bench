# Curator Fact Sheet

## Model

- One logical key; finite replicas, clients, values, vector-clock counters,
  client epochs, and network bound.
- `Home` is the fixed preference set for the key. `ReadQ` and `WriteQ` count
  distinct actual responders/holders.
- A version is `{value, clock}`. Strict vector-clock dominance is componentwise
  `<=` with at least one `<`. Equal or incomparable clocks do not dominate one
  another.
- Every store and returned context is canonicalized to all maximal versions.
  Hints are independent payloads and are not pruned when their version becomes
  dominated in the fallback holder's ordinary store.

## Communication

- `network` is an unordered set of uniform messages. Re-inserting the same
  message is idempotent.
- Any message can be lost through `Drop`.
- Aggregate fair message service requires some message to be delivered or
  dropped while the bounded network remains nonempty. This guarantees that a
  fully clogged network frees a slot, not per-message starvation freedom.
- Write/read/repair/handoff retries reconstruct the exact operation from
  persistent client or hint state.
- Client epochs reject stale acknowledgements and read responses.

## Sloppy writes and hinted handoff

- A write names a logical `target` in `Home` and an actual `holder`.
- If the target is up, the holder must equal it.
- A fallback is allowed only while the target is down and the holder is an up
  non-home replica.
- A fallback merge also persists `(target, version)` in the holder's hints.
- Write completion counts distinct holders, so one fallback cannot count twice
  for two unavailable targets.

## Reads, siblings, and repair

- An up replica snapshots its complete maximal sibling set into a response.
- A read quorum counts distinct responding replicas.
- Completion returns the maximal union of all responses, preserving concurrent
  siblings and pruning dominated versions.
- Repair sends the complete returned sibling set and merges it canonically; it
  never chooses an arbitrary winner.

## Faults and persistence

- Crash changes only `up`. Stores and hints persist.
- Handoff delivery merges at the recovered logical home and emits an ack.
- Only delivery of the matching ack to an up holder removes the hint.
- Lost ack therefore retains the hint; redelivery and re-ack are idempotent.

## Fairness and liveness

- Arbitrary loss/crash admits permanent starvation.
- `Spec` gives strong fairness to every client/replica read retry and to
  matching request/response delivery for each client/replica pair's current
  epoch, aggregate strong fairness to other retries/deliveries and
  nonempty-network service, weak fairness to completion, and no fairness to
  crash/recovery.
- `Liveness` is conditional on an eventually permanent up quorum. Under that
  assumption every read eventually leaves `reading`; a transient quorum
  followed by permanent loss is allowed to stall.
- Hidden lasso fixtures separately remove retry, request-delivery,
  response-delivery, completion, or aggregate message-service fairness to expose
  stalls, including a down-destination message clogging the final slot.

## Required distinguishing cases

1. lost handoff ack and idempotent retry;
2. concurrent incomparable siblings;
3. dominated-version pruning;
4. one fallback counted once for multiple down targets;
5. recovery with persistent hint;
6. read repair preserves all siblings;
7. target/holder roles are not conflated;
8. stable-period progress versus arbitrary-loss impossibility.
9. an older hint survives even if a newer local version dominates its payload.
