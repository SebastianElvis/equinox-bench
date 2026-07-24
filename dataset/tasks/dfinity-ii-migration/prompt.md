# Natural-language formalization task

## Model

Model canisters hosted on subnets with versioned routing tables, bidirectional
streams, stream headers/signals, and per-canister request queues. A bounded
procedure migrates one canister between subnets while requests remain active.

## State

`stream` stores indexed inter-subnet messages and signals; `headers` tracks
consumed indices. `routing_table` is a history of registry versions.
`subnet` contains hosted canister state and queues. `next_req_id` generates
requests. `migration_procedure` records per-canister migration phase and
switch version; `migration_count` bounds migrations.

## Communication

Requests/responses are appended to streams, inducted in order, and
acknowledged or rejected by reverse signals. Routing may reroute a message
after registry changes. Queue history retains processed entries.

## Transitions

Ordinary actions send requests/responses, induct messages/signals, process
responses, and update local registry views. Migration starts, stops the
canister, waits for universal observation, copies state, switches the routing
table, starts the destination copy, and finishes only after stream conditions
make old-route messages safe. `Idle` permits stuttering.

## Faults

No crash or Byzantine faults are modeled. Registry propagation and message
induction are asynchronous.

## Fairness

`Spec` includes `Response_Fairness_Condition` in addition to stuttering
closure.

## Properties

Require capped requests/registry length, `Inv_Queues_Correct`,
`Inv_In_Order`, `Inv_At_Most_One_Response`, and `Guaranteed_Response`.

## Observable Interface

Expose every source constant; variables `stream`, `routing_table`, `headers`,
`subnet`, `next_req_id`, `migration_procedure`, `migration_count`; all
request/response, stream induction, routing, registry, migration phase, and
canister stop/copy/switch/start/finish actions; `Init`, `Idle`, `Next`,
`Spec`, and all Properties operators.

## Deliverables

Write executable `Solution.tla`, preserving indexed stream semantics.

## Source record
Grounded in DFINITY's pinned [canister migration model](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/ii-migration/II_Migration.tla).
