# Natural-language formalization task

## Model

Model canisters and subnets under a versioned registry, with indexed
inter-subnet streams and a bounded parent/child split. This version factors
message induction, canister execution, and registry operations into supplied
modules and uses an explicit flushing state machine.

## State

`stream`, `registry`, `headers`, `subnet`, and `next_req_id` are shared by the
factored subprotocols. `splitting_procedure` maps the selected canister set
through enacted, flushing-parent-to/from-all, flushing-to-child, and finished
states. `split_count` and `rescheduling_count` bound exploration.

## Communication

Requests/responses use indexed streams and signals. Registry updates affect
routing asynchronously. Flush states snapshot incoming/outgoing indices and
wait until all relevant traffic crosses those barriers.

## Transitions

`Enact_Split_Subnet` creates the child/routing state and records the registry
version. `Start_Flush_Parent_To_And_From_All` records parent barriers for all
remote subnets; after they drain, `Start_Flush_To_Child` records the final
parent-child barrier. `Finish_Split` removes transitional routing state only
after that stream drains. `Next` interleaves these steps with all instantiated
message-induction, registry, and canister-execution actions.

## Faults

No crashes or Byzantine faults; asynchronous registry observation and stream
delivery provide concurrency.

## Fairness

`Spec` includes the source `Response_Fairness_Condition`.

## Properties

Require request/registry caps, `Inv_Queues_Correct`, `Inv_In_Order`,
`Inv_At_Most_One_Response`, and `Guaranteed_Response`; retain source sanity
predicates for disabling split/execution subbehaviors.

## Observable Interface

Expose every source constant; variables `stream`, `registry`, `headers`,
`subnet`, `next_req_id`, `splitting_procedure`, `split_count`,
`rescheduling_count`; split-state constructors/predicates,
`Enact_Split_Subnet`, `Start_Flush_Parent_To_And_From_All`,
`Start_Flush_To_Child`, `Finish_Split`, `Splitting_Procedure`, `Init`, `Idle`,
`Next`, `Spec`, and all Properties operators.

## Deliverables

Write executable `Solution.tla` with the factored subprotocol behavior and
two-stage flushing barriers.

## Source record
Grounded in DFINITY's pinned [second subnet-splitting model](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/subnet-splitting-v2/Subnet_Splitting_v2.tla)
and [its guide](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/subnet-splitting-v2/README.md).
