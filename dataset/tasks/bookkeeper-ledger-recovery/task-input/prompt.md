# Natural-language formalization task

## Model

Model one Apache BookKeeper ledger replicated over `Bookies`, with multiple
`Clients`. `WriteQuorum` is the ensemble size used for normal writes and
`AckQuorum` is the number of confirmations needed to acknowledge an entry.
Bound entry creation by `SendLimit` and outstanding operations by
`InflightLimit`. Entry identifiers start at one and last-add-confirmed starts
at zero.

## State

Metadata records whether the ledger is open, in recovery, or closed; its
ordered fragments and ensembles; final entry; and version. Each bookie records
stored entries, whether the ledger is fenced, and its last-add-confirmed.
Each client records its metadata view and version, status, current fragment,
pending adds, last-add-pushed and confirmed, per-entry acknowledgers,
confirmed fences, and recovery-phase read/write state. Communication uses an
asynchronous set of request and response messages.

Initially all bookies are empty and unfenced, metadata is uninitialized, every
client is inactive, and the network is empty. One client can create the open
ledger with a valid write ensemble.

## Communication

Clients broadcast add, fencing-read, recovery-read, and write-back requests to
the relevant quorum. Bookies respond asynchronously. A normal add succeeds
only while that bookie is not fenced. Fencing reads fence before replying.
Recovery reads are also fencing so a negative answer cannot later become
positive. Messages may be delayed and responses arrive in any order.

## Transitions

- The original writer pipelines bounded sequential entries to its current
  ensemble. It acknowledges an entry after `AckQuorum` successful responses
  and advances last-add-confirmed only across a contiguous confirmed prefix.
- A fenced response or an unavailable ensemble triggers an ensemble change.
  Metadata versioning serializes changes; pending writes targeting the old
  fragment are resent to the new ensemble.
- A recovery client atomically marks an open ledger in recovery, fences the
  last fragment's write quorum, and gathers enough last-add-confirmed replies
  to cover every possible acknowledgement quorum.
- Recovery reads entries sequentially from the current fragment. Positive
  responses determine the entry to write back; sufficiently many negative
  responses establish the last recoverable entry; inconclusive responses wait
  for more.
- Write-back uses the same acknowledgement and ensemble-change mechanisms.
  When recovery reaches the first unrecoverable entry it closes metadata at
  the prior entry. Failed metadata races withdraw or abort the affected
  client.
- A normal writer may close successfully only while its metadata view is
  current; recovery closes through its dedicated action.

## Faults

The model permits arbitrary message delay and bookie/ensemble unavailability
through nondeterministic delivery and response choices. It does not model
ordinary reads, explicit process crash state, or journal data loss. Fencing
must prevent an old writer from obtaining a late acknowledgement that recovery
has already truncated.

## Fairness

The source supplies a liveness condition stating that eventually no client is
still open or in recovery. The base `Spec` itself is the stuttering closure of
`Init` and `Next`; do not silently strengthen it with delivery fairness.

## Properties

`O38` constrains metadata, bookies, clients, and messages. A client's
metadata view may not diverge from metadata at the same version. Every entry
acknowledged to an application must remain readable from every applicable
quorum, including after fencing, ensemble replacement, recovery write-back,
and close.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `AckQuorum`, `AddEntryRequestMessage`, `AddEntryResponseMessage`, `Bookies`, `CLIENT_WITHDRAWN`, `Clients`, `FenceRequestMessage`, `FenceResponseMessage`, `InflightLimit`, `NeedMoreResponses`, `Nil`, `NoSuchEntry`, `OK`, `RECOVERY_ABORTED`, `ReadRequestMessage`, `ReadResponseMessage`, `STATUS_CLOSED`, `STATUS_IN_RECOVERY`, `STATUS_OPEN`, `SendLimit`, `Unknown`, `WriteQuorum`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1`, `A10(cid)`, `A11(cid)`, `A12(cid)`, `A13(cid)`, `A14(cid)`, `A15(cid)`, `A16(cid)`, `A17(cid)`, `A18(cid)`, `A19(include_bookies, exclude_bookies)`, `A2`, `A20`, `A21`, `A22(c, msg, responses)`, `A23(c, msg, responses)`, `A24(c, msg, responses)`, `A25(c, is_recovery)`, `A26(cid)`, `A27(cid)`, `A28(cid)`, `A29(cid)`, `A3`, `A30(c, is_recovery)`, `A31(c, entry)`, `A32(ensemble, include_bookies, exclude_bookies)`, `A4`, `A5(c, recovery)`, `A6(cid)`, `A7(cid)`, `A8(cid)`, `A9(cid)`
- Operators: `Init`, `Next`, `O1(c, entry_id, bookie)`, `O10`, `O11(fragment_id, fragments)`, `O12(entry_id, fragments)`, `O13(c, entry, ensemble, recovery)`, `O14(add_entry_msg, success)`, `O15(c, ensemble)`, `O16(msg)`, `O17(msg)`, `O18(c, entry_id, ensemble)`, `O19(s, cohort_size)`, `O2`, `O20(cid)`, `O21(confirmed)`, `O22(c, confirmed, lac)`, `O23(op, curr_fragment)`, `O24`, `O25`, `O26`, `O27(c)`, `O28(c, msg, responses)`, `O29(c, op)`, `O3`, `O30`, `O31`, `O32`, `O33(c, responses)`, `O34`, `O35(include_bookies, exclude_bookies)`, `O36(c, pending_op)`, `O37`, `O38`, `O39(c, first_entry_id, new_ensemble)`, `O4`, `O40`, `O41`, `O5`, `O6`, `O7(ensemble, entry_id)`, `O8`, `O9`, `Spec`

## Deliverables

Write an executable `Solution.tla` module implementing this state machine and
observable interface.
