# Natural-language formalization task

## Model

Specify the load/store fragment of the Alpha shared-memory model. A finite set
of processors issues reads and masked writes to a set of addresses. Requests
from one processor may be executed out of program order when they concern
different addresses. Operations to the same address remain ordered.

## State

The interface state is `aInt`. For each processor, `reqSeq` records every
received request, its chosen result or new value, its source, and whether a
response was sent. `beforeOrder` is a monotonically growing strict partial
order over request identifiers. Initial memory is the constant function
`InitMem`. In this task the environment issues only `Rd` and `Wr` requests.

## Shared-memory interaction

A read returns the value of its source write, or the initial value if no write
precedes it. A masked write combines its data with its source value; a
full-mask write needs no source. Responded writes to one address are totally
ordered. A source must precede the operation that reads from it, and no
intervening write to that address may occur between them.

## Transitions

`ReceiveRequest(proc, req)` appends a request supplied by the environment.
`ChooseNewData(proc, idx)` nondeterministically selects an allowed source and
result while preserving the ordering axioms. `SendResponse(proc, idx)` returns
the chosen read value or write acknowledgement, preserving same-address
response order. `ExtendBefore` may add order edges while maintaining all
axioms. `Next` is their disjunction.

## Faults

There are no crashes or message faults. Weakness comes solely from Alpha's
permitted reordering of different-address requests and nondeterministic
selection among executions consistent with the axioms.

## Fairness

Every non-barrier request must eventually receive a response. Stuttering is
allowed, and the liveness condition is otherwise the one stated by the Alpha
model.

## Properties

`BeforeOrderOK` requires an irreflexive transitive order, source order,
same-address request order, total order of responded writes, and correct value
selection. `TypeInvariant` types queues and order edges. `Liveness` requires
eventual response to every issued request.

## Observable Interface

- Constants and data operators: `Proc, Adr, DataLen, InitMem, Data, AllOnes`
- Interface constants: `RequestFromEnv, ResponseToEnv`
- Variables: `aInt, reqSeq, beforeOrder`
- Request kinds admitted by this task: `Rd, Wr`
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
whose SHA-256 is
`d169d5b1e541741bba275f40de4b68b1adf108579f8c0a4b8b5d94116153d69a`.
The archive attributes the Alpha model to Leslie Lamport, Mark Tuttle, and
Yuan Yu. It contains no redistribution license; this package is
`license_pending_private_calibration_only` and is not release-eligible.
