# Natural-language formalization task

## Model

Specify the published Wildfire Challenge cache-coherence protocol for a NUMA
multiprocessor. Processors and memories attach to local switches, and local
switches communicate through one global switch. Each address has a home local
switch and each processor has a local switch. Reconstruct the published
challenge model as given, including its documented intentionally inserted
safety bug; do not silently repair it.

## State

`cache` records each processor's per-address coherence state, pending
acknowledgement flag, and sequence of data versions. `memDir` records the
directory writer, readers, and memory data. `Q` contains non-FIFO message
queues in the processor/local-switch and local-switch/global-switch
directions. `fillQ` carries data fills separately. `reqQ` and `respQ` contain
processor requests and responses. `locked` records each processor's LL/SC
reservation, and `aInt` is the external Alpha interface.

## Communication

Control messages include shared and exclusive requests, upgrades, forwarded
gets, invalidations, victim write-backs and acknowledgements, fill markers,
comsig messages, and shadow-clearing messages. Message queues are not FIFO,
but `MustFollow` and `CanDequeueMsgSet` constrain overtaking. Fills carrying
data travel on a separate unordered network. Remote requests traverse a local
switch, the global switch, and the address's home switch. Shadowing may loop
messages through the global switch even for a locally attached processor.

## Transitions

Processors receive requests and send responses, evict lines, consume control
messages and fills, execute eligible operations from cache, or issue
directory requests. Home switches process requests and victims. Local and
global switches forward message sets between queue layers. Reads and writes
retire through `ProcRetireRdOrWr`; LL/SC updates `locked`; `MB` waits for
preceding communication signals before retirement. `Next` is the union of
all processor, local-switch, and global-switch actions.

## Faults

There are no crash failures. Messages can be delayed and processed out of
FIFO order subject to explicit ordering constraints. The upstream module
announces that one safety bug was deliberately inserted for the verification
challenge. The archive does not provide a corrected transition system or
identify the defective action.

## Fairness

Weak fairness applies to processing the head of each response, request, and
control-message queue and to receipt of each pending fill. The model does not
require arbitrary out-of-order queue elements to overtake a blocked head.

## Properties

`TypeInvariant` types every protocol component. `MessageInvariant` constrains
message location, direction, and compatible bundled messages.
`MiscellaneousInvariant` requires a reserved address not to have an invalid
cache entry. The temporal `Spec` combines `Init`, stuttering closure of
`Next`, and the queue-processing liveness assumptions. The task reproduces
the published challenge model and therefore does not assert that these
properties prove refinement to Alpha.

## Observable Interface

- Topology and data constants: `Proc, Adr, DataLen, LS, ProcLS, AdrLS, InitMem`
- Interface constants: `RequestFromEnv, ResponseToEnv`
- Variables: `cache, memDir, Q, fillQ, reqQ, respQ, locked, aInt`
- Required processor actions: `ProcReceiveRequest(p, req)`,
  `ProcSendResponse(p, idx)`, `ProcEvictCacheLine(p, adr)`,
  `ProcReceiveMsg(p, idx)`, `ProcReceiveFill(p, m)`,
  `ProcExecuteFromCache(p, idx)`, `ProcIssueDirReq(p, idx)`
- Required switch actions: `LSReceiveRequestFromProc(p, idx)`,
  `LSReceiveRequestFromGS(ls, idx)`, `LSReceiveVictimFromProc(p, idx)`,
  `LSReceiveVictimFromGS(ls, idx)`, `LSForwardMsgsToProcs(ls, idx)`,
  `LSForwardMsgsToGS(p, idx)`, `GSForwardMsgsToLS(ls, idx)`
- Required operators: `TypeInvariant, MessageInvariant,
  MiscellaneousInvariant, Init, Next, Liveness, Spec`

Names and parameter order are exact. Auxiliary definitions are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal that
implements the published challenge protocol.

## Provenance

This task is grounded in the human-authored 2000
[Wildfire Verification Challenge archive](https://lamport.org/tla/wildfire-challenge.zip),
SHA-256
`d169d5b1e541741bba275f40de4b68b1adf108579f8c0a4b8b5d94116153d69a`.
The archive attributes this specification to Leslie Lamport, Madhu Sharma,
and Mark Tuttle and names the protocol designers. It contains no
redistribution license; this package is
`license_pending_private_calibration_only` and is not release-eligible.
