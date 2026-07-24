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

`TypeOK` constrains metadata, bookies, clients, and messages. A client's
metadata view may not diverge from metadata at the same version. Every entry
acknowledged to an application must remain readable from every applicable
quorum, including after fencing, ensemble replacement, recovery write-back,
and close.

## Observable Interface

- Constants: `Bookies, Clients, WriteQuorum, AckQuorum, SendLimit,
  InflightLimit, Nil, NoSuchEntry, Unknown, OK, NeedMoreResponses,
  STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED, CLIENT_WITHDRAWN,
  RECOVERY_ABORTED`
- Variables: `meta_status, meta_fragments, meta_last_entry, meta_version,
  b_entries, b_fenced, b_lac, clients, messages`
- Required operators: `Init, Next, Spec, TypeOK,
  NoDivergenceBetweenClientAndMetaData, AllAckedEntriesAreReadable, Liveness`
- Required actions: `ClientCreatesLedger(cid),
  ClientSendsAddEntryRequests(cid), ClientReceivesAddConfirmedResponse(cid),
  ClientReceivesAddFencedResponse(cid), ClientChangesEnsemble(cid),
  ClientResendsPendingAddOp(cid), ClientClosesLedgerSuccess(cid),
  ClientClosesLedgerFail(cid), ClientStartsRecovery(cid),
  ClientReceivesFencingReadLacResponse(cid),
  ClientSendsRecoveryReadRequests(cid),
  ClientReceivesRecoveryReadResponse(cid), ClientWritesBackEntry(cid),
  RecoveryClientClosesLedger(cid)`

Names and parameter order are exact. Auxiliary state is allowed.

## Deliverables

Write an executable `Solution.tla` module implementing this state machine and
observable interface.

## Source record
Reconstructed from the pinned, licensed BookKeeper protocol model and its
protocol/defect report:

- https://github.com/Vanlightly/bookkeeper-tlaplus/blob/fe199dc717b5723f5308aca74eda6ab3b03917e5/BookKeeperProtocol.tla
- https://github.com/Vanlightly/bookkeeper-tlaplus/blob/fe199dc717b5723f5308aca74eda6ab3b03917e5/README.md
