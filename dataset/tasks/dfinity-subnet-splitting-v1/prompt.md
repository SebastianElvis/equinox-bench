# Natural-language formalization task

## Model

Model versioned registry routing, subnets/canisters, indexed message streams,
and a bounded procedure that splits a selected canister set from a parent
into a child subnet while requests continue.

## State

`stream`, `headers`, and `subnet` hold indexed messages/signals, consumed
indices, canister queues and execution state. `registry` is a history
containing routing and subnet metadata. `migration_procedure` records
enactment, watched incoming/outgoing indices, unhalting, and migration-list
removal; counters bound requests, migration, and rescheduling.

## Communication

Requests/responses use ordered streams with reverse acknowledgments/rejections
and routing-based rerouting. Each subnet updates its local registry
asynchronously.

## Transitions

Ordinary execution sends, inducts, and processes request/response traffic.
Splitting creates the child subnet and moves selected canister state, updates
registry routing and migration lists, records parent-to/from-child stream
indices after the new registry is observed, waits for watched streams to
drain, unhalts both subnets, removes the migration-list entry, and finishes.
Messages routed under older versions remain safe through the recorded-index
barriers.

## Faults

No crashes or Byzantine faults; registry propagation and stream processing
are asynchronous.

## Fairness

`Spec` includes `Response_Fairness_Condition`.

## Properties

Require request/registry caps, queue correctness, in-order processing,
at-most-one response, and `Guaranteed_Response`.

## Observable Interface

Expose every source constant; variables `stream`, `registry`, `headers`,
`subnet`, `next_req_id`, `migration_procedure`, `migration_count`,
`rescheduling_count`; all source registry, request/response, induction,
split/move/index-record/unhalt/remove/finish actions; `Init`, `Idle`, `Next`,
`Spec`, and all Properties operators.

## Deliverables

Write executable `Solution.tla`, preserving stream-index barriers.

## Source record
Grounded in DFINITY's pinned [first subnet-splitting model](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/subnet-splitting/Subnet_Splitting.tla).
