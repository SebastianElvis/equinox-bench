# Natural-language formalization task

## Model

Specify the Alpha load-locked/store-conditional fragment with memory
barriers. A finite set of processors issues `LL`, masked `SC`, and `MB`
requests. The model combines reservation-style conditional updates with
barrier ordering across requests that could otherwise execute out of order.

## State

The interface variable is `aInt`. `reqSeq` records each processor's accepted
requests, selected values and sources, response status, and conditional-store
failure. `beforeOrder` is a monotonically growing strict partial order over
request identifiers. `InitMem` supplies initial address values. Barriers have
no data result and receive no response.

## Shared-memory interaction

An `LL` reads from initial memory or the latest eligible successful store. A
successful `SC` performs its masked update and requires a matching preceding
`LL` by the same processor to the same address, with no intervening successful
store by another processor. An `SC` may instead fail without changing memory.
An `MB` orders every earlier request before every later request from the same
processor, including LL/SC operations on different addresses.

## Transitions

`ReceiveRequest(proc, req)` accepts an `LL`, `SC`, or `MB`.
`ChooseNewData(proc, idx)` chooses a load result, successful masked update, or
failed conditional outcome consistent with the order axioms.
`SendResponse(proc, idx)` returns load data or a conditional-store
success/failure acknowledgement; barriers do not respond. `ExtendBefore`
grows the execution order while preserving all axioms. `Next` combines these
actions.

## Faults

There are no process or communication failures. Conditional-store failure is
ordinary behavior. Weak-memory nondeterminism remains in partial ordering,
source selection, and operations not constrained by a barrier.

## Fairness

Every accepted `LL` and `SC` must eventually receive a response. An `MB`
receives none. Stuttering is permitted.

## Properties

`BeforeOrderOK` simultaneously enforces the LL/SC pairing axiom and the
barrier-induced request-order axiom, together with strict partial order,
source order, successful-store serialization, and value correctness.
`TypeInvariant` types all state, and `Liveness` requires eventual response to
each non-barrier request.

## Observable Interface

- Constants and data operators: `Proc, Adr, DataLen, InitMem, Data, AllOnes,
  Failed, NotChosen`
- Interface constants: `RequestFromEnv, ResponseToEnv`
- Variables: `aInt, reqSeq, beforeOrder`
- Request kinds admitted by this task: `LL, SC, MB`
- Required actions: `ReceiveRequest(proc, req)`,
  `ChooseNewData(proc, idx)`, `SendResponse(proc, idx)`, `ExtendBefore`
- Required operators: `Request, Response, ReqSeqEntry, BeforeOrderOK, Init,
  TypeInvariant, Next, Liveness, InnerSpec`

Names and parameter order are exact. Auxiliary definitions are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal that
implements this request-language scope.

## Provenance

This task is grounded in the human-authored 2000
[Wildfire Verification Challenge archive](https://lamport.org/tla/wildfire-challenge.zip),
SHA-256
`d169d5b1e541741bba275f40de4b68b1adf108579f8c0a4b8b5d94116153d69a`.
The archive attributes the Alpha model to Leslie Lamport, Mark Tuttle, and
Yuan Yu. It has no redistribution license; this package is
`license_pending_private_calibration_only` and is not release-eligible.
