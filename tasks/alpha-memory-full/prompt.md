# Natural-language formalization task

## Model

Specify the full Alpha memory model for a finite collection of processors and
addresses. Processors may issue reads, masked writes, load-locked,
store-conditional, and memory-barrier requests. The model describes legal
weak-memory executions by a partial order rather than a single global program
order.

## State

`aInt` is the external request/response interface. `reqSeq` maps each
processor to all accepted requests and their execution metadata.
`beforeOrder` is a monotonically growing strict partial order over request
identifiers. `InitMem` supplies initial address values. Entries record chosen
data, their source, response status, or conditional-store failure.

## Shared-memory interaction

Same-address requests from one processor are ordered, while different-address
requests may reorder unless separated by `MB`. Reads and partial writes obtain
data from initial memory or an eligible preceding write. Responded writes and
successful conditionals to one address are totally ordered. A successful
`SC` requires a matching earlier `LL` with no intervening write by another
processor. Barriers order earlier requests before later ones but have no
response.

## Transitions

`ReceiveRequest(proc, req)` accepts any of the five request kinds.
`ChooseNewData(proc, idx)` chooses read results, write results, and successful
or failed conditional outcomes consistent with all axioms.
`SendResponse(proc, idx)` responds to every non-barrier request while
preserving same-address response order. `ExtendBefore` adds order edges.
`Next` is the disjunction of these actions.

## Faults

There are no crashes or message faults. Failed store-conditionals are modeled
as ordinary outcomes. Weak-memory nondeterminism comes from partial ordering,
source selection, and permitted different-address reordering.

## Fairness

Every non-barrier request eventually receives a response. Memory barriers
receive none. Stuttering is allowed.

## Properties

`BeforeOrderOK` is the central safety predicate: it combines strict partial
order, source order, same-address and barrier request order, write
serialization, LL/SC pairing, and value correctness. `TypeInvariant` types
the state. `Liveness` requires eventual response.

## Observable Interface

- Constants and data operators: `Proc, Adr, DataLen, InitMem, Data, AllOnes,
  Failed, NotChosen`
- Interface constants: `RequestFromEnv, ResponseToEnv`
- Variables: `aInt, reqSeq, beforeOrder`
- Request kinds admitted by this task: `Rd, Wr, LL, SC, MB`
- Required actions: `ReceiveRequest(proc, req)`,
  `ChooseNewData(proc, idx)`, `SendResponse(proc, idx)`, `ExtendBefore`
- Required operators: `Request, Response, ReqSeqEntry, BeforeOrderOK, Init,
  TypeInvariant, Next, Liveness, InnerSpec`

Names and parameter order are exact. Auxiliary definitions are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal that
implements the complete request language.

## Provenance

This task is grounded in the human-authored 2000
[Wildfire Verification Challenge archive](https://lamport.org/tla/wildfire-challenge.zip),
SHA-256
`d169d5b1e541741bba275f40de4b68b1adf108579f8c0a4b8b5d94116153d69a`.
The archive attributes the Alpha model to Leslie Lamport, Mark Tuttle, and
Yuan Yu. It has no redistribution license; this package is
`license_pending_private_calibration_only` and is not release-eligible.
