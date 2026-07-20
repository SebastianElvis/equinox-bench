# Natural-language formalization task

## Model

Specify the Alpha load/store memory model extended with memory barriers. A
finite set of processors issues reads, masked writes, and barriers. Requests
to different addresses may ordinarily execute out of program order, but a
barrier orders earlier requests before later requests from the same processor.

## State

The interface state is `aInt`. `reqSeq` maps every processor to its sequence
of accepted requests and execution metadata. `beforeOrder` is a monotonically
growing strict partial order over request identifiers. `InitMem` gives initial
address contents. The environment issues only `Rd`, `Wr`, and `MB` requests.
Barrier entries have no data result and receive no response.

## Shared-memory interaction

Reads select an initial-memory or write source. Masked writes combine the
source with new data. Same-address operations from one processor remain
ordered, responded writes to an address are totally ordered, and values come
from the latest eligible write. In addition, if a barrier lies between two
requests in one processor's request sequence, the first must precede the
second even when their addresses differ.

## Transitions

`ReceiveRequest(proc, req)` appends a request. `ChooseNewData(proc, idx)`
chooses a legal source and result for a non-barrier request.
`SendResponse(proc, idx)` returns a read value or write acknowledgement.
`ExtendBefore` adds legal order edges. `Next` combines these actions.

## Faults

There are no process or communication failures. The only relaxed behavior is
the execution order allowed for different-address operations not separated by
a memory barrier.

## Fairness

Every non-barrier request must eventually receive a response. A barrier
generates no response. Stuttering remains permitted.

## Properties

`BeforeOrderOK` enforces strict partial order, source order, same-address
request order, barrier-induced request order, write serialization, and the
value axiom. `TypeInvariant` types all internal state. `Liveness` covers every
non-barrier request.

## Observable Interface

- Constants and data operators: `Proc, Adr, DataLen, InitMem, Data, AllOnes`
- Interface constants: `RequestFromEnv, ResponseToEnv`
- Variables: `aInt, reqSeq, beforeOrder`
- Request kinds admitted by this task: `Rd, Wr, MB`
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
