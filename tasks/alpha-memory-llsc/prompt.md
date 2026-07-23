# Natural-language formalization task

## Model

Specify the Alpha load-locked/store-conditional fragment. A finite set of
processors accesses shared addresses using `LL` and masked `SC` requests.
Each successful store-conditional must be justified by an earlier matching
load-locked from the same processor.

## State

The interface variable is `aInt`. `reqSeq` records accepted requests, chosen
values, sources, and response status. `beforeOrder` is a growing strict
partial order over request identifiers. `InitMem` supplies initial data.
The environment issues only `LL` and `SC` requests. A failed conditional store
has the distinguished result `Failed` and does not change memory.

## Shared-memory interaction

A load-locked reads from initial memory or the most recent eligible successful
store. A successful store-conditional performs its masked update and must
have a matching earlier load-locked to the same address. No successful
store-conditional by another processor may lie between the matching pair.
Every conditional store unlocks the processor whether it succeeds or fails.
Successful stores to one address are totally ordered.

## Transitions

`ReceiveRequest(proc, req)` accepts an `LL` or `SC`.
`ChooseNewData(proc, idx)` chooses a read result, a successful masked update,
or a failed conditional result consistent with the LL/SC axiom.
`SendResponse(proc, idx)` returns the loaded value or success/failure
acknowledgement. `ExtendBefore` grows the execution order without violating
the axioms. `Next` combines these actions.

## Faults

There are no crash or communication faults. Conditional-store failure is
normal protocol behavior, including failure when no valid reservation can
justify success.

## Fairness

Every accepted `LL` and `SC` request must eventually receive a response.
Stuttering is permitted.

## Properties

`BeforeOrderOK` includes the LL/SC pairing axiom, strict and transitive order,
source order, request order, write serialization, and value correctness.
`TypeInvariant` types request metadata and order edges. `Liveness` requires
eventual response.

## Observable Interface

- Constants and data operators: `Proc, Adr, DataLen, InitMem, Data, AllOnes,
  Failed, NotChosen`
- Interface constants: `RequestFromEnv, ResponseToEnv`
- Variables: `aInt, reqSeq, beforeOrder`
- Request kinds admitted by this task: `LL, SC`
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
