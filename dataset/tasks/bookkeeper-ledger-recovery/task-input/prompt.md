# Natural-language formalization task

## Model

Model one Apache BookKeeper ledger replicated over `Bookies`, with multiple
`Clients`. `WriteQuorum` is the ensemble size used for normal writes and
`AckQuorum` is the number of confirmations needed to acknowledge an entry.
Bound entry creation by `SendLimit` and outstanding operations by
`InflightLimit`. Entry identifiers start at one and last-add-confirmed starts
at zero.

## State

`V8`, `V6`, `V7`, and `V9` are metadata status, ordered fragments, final
entry, and version. `V1`, `V2`, and `V3` map each bookie to stored entries,
fenced status, and last-add-confirmed. `V4` maps each client to its state.
Each client state records its metadata view and version, status, current fragment,
pending adds, last-add-pushed and confirmed, per-entry acknowledgers,
confirmed fences, and recovery-phase read/write state. Communication uses an
asynchronous message bag `V5`.

Each entry is a record with fields `"id"` and `"data"`. Each fragment in `V6`
is a record with fields `"id"`, `"ensemble"`, and `"first_entry_id"`. The
`"id"` field holds the position of the fragment in the sequence. Each pending
add is a record with fields `"entry"`, `"fragment_id"`, and `"ensemble"`.

Each client state in `V4` is a record with these fields:

- `"id"` holds the client.
- `"meta_version"` and `"status"` hold the metadata version and the status.
  Both are `Nil` initially.
- `"fragments"` and `"curr_fragment"` hold the known fragments and the current
  fragment.
- `"pending_add_ops"` holds the set of pending adds.
- `"lap"` and `"lac"` hold the last-add-pushed and last-add-confirmed.
- `"confirmed"` maps each entry id to the set of bookies that confirmed it.
- `"fenced"` holds the bookies that confirmed a fence.
- `"recovery_ensemble"` holds the last fragment ensemble at recovery start.
- `"curr_read_entry"` holds the entry id under a recovery read, or `Nil`.
- `"read_responses"` holds the read-response messages for that entry id.
- `"recovery_phase"` holds the recovery phase.
- `"last_recoverable_entry"` holds the last recoverable entry id, or `Nil`.

`V5` maps each sent message record to a delivery count. The count is `1` for
a deliverable message, `-1` for a lost message, and `0` for a processed or
discarded message. Every message has the fields `"type"`, `"bookie"`, and
`"cid"`. The `"type"` field holds the message-kind constant. The other fields
depend on the kind:

- An add request also has `"entry"`, `"lac"`, and `"recovery"`.
- An add response also has `"entry"`, `"recovery"`, and `"success"`.
- A fencing-read request has no other fields.
- A fencing-read response also has `"lac"`.
- A recovery-read request also has `"entry_id"` and `"fence"`.
- A recovery-read response also has `"entry"`, `"fence"`, and `"code"`. The
  `"code"` field is `OK` or `NoSuchEntry`.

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
- A recovery client atomically marks an open ledger in recovery, sends fencing
  requests to the last fragment ensemble, and gathers enough
  last-add-confirmed replies to cover every possible acknowledgement quorum.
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

`A21` adds weak fairness for `Next` and requires the ledger to be closed
infinitely often. Closure means that metadata is closed and at least one
client is closed. The base `Spec` is the stuttering closure of `Init` and
`Next`; do not add delivery fairness to it.

## Properties

`O38` constrains metadata and bookie state. `O25` requires closed metadata to
match exactly one closed client's last-add-confirmed and forbids every other
non-recovery client from confirming beyond the metadata endpoint. `O2`
requires every acknowledged entry to remain on at least one bookie in the
entry's metadata ensemble. `O3` requires every closed entry to reach
`AckQuorum`. `O26` requires entry data to equal its entry id.

`O4`, `O10`, `O31`, and `O6` are the client, fragment, pending-add, and entry
record sets. `O5` is the client-status set. `O8` is `1..SendLimit`. `O24` is
the entry with id zero and data `Nil`. `O30`, `O9`, and `O34` are recovery
phases zero, one, and two. `O20(cid)` is the initial client record. `O40` and
`O41` are the bookie-state and metadata-state tuples.

`O11` selects a fragment by sequence index. `O12` selects the fragment for an
entry id. `O19` tests quorum coverage. `O35` selects a valid new ensemble.
`O39` replaces or appends the current fragment. `O37` is the union of all
permutations of `Bookies` and `Clients`.

`O13`, `O15`, and `O18` construct add, fencing, and recovery-read request
sets. `O14`, `O16`, and `O17` construct their response records. `O32` selects
read responses, and `O33` classifies them. `O1`, `O21`, and `O22` update
confirmation state and its contiguous prefix. `O23`, `O27`, `O28`, and `O29`
test resend and read-response conditions. `O36` changes a pending operation to
the current ensemble.

`A9`, `A15`, `A10`, `A11`, `A6`, `A14`, `A8`, and `A7` are the normal
create, send, receive-success, receive-fenced, change-ensemble, resend,
close-success, and close-failure actions. `A17`, `A12`, `A16`, `A13`, `A18`,
`A28`, `A26`, `A29`, and `A27` are the recovery start, receive-fence, send-read,
receive-read, write-back, receive-write, change-ensemble, resend, and close
actions. `A1` through `A4` are the four bookie response actions. `A5`, `A25`,
`A30`, and `A31` are the shared change, receive-add, resend, and send helpers.
`A19`, `A20`, and `A32` expose the availability, closure, and ensemble
predicates. `A22` through `A24` are the negative, positive, and unknown
read-result branches.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `AckQuorum`, `AddEntryRequestMessage`, `AddEntryResponseMessage`, `Bookies`, `CLIENT_WITHDRAWN`, `Clients`, `FenceRequestMessage`, `FenceResponseMessage`, `InflightLimit`, `NeedMoreResponses`, `Nil`, `NoSuchEntry`, `OK`, `RECOVERY_ABORTED`, `ReadRequestMessage`, `ReadResponseMessage`, `STATUS_CLOSED`, `STATUS_IN_RECOVERY`, `STATUS_OPEN`, `SendLimit`, `Unknown`, `WriteQuorum`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1`, `A10(cid)`, `A11(cid)`, `A12(cid)`, `A13(cid)`, `A14(cid)`, `A15(cid)`, `A16(cid)`, `A17(cid)`, `A18(cid)`, `A19(include_bookies, exclude_bookies)`, `A2`, `A20`, `A21`, `A22(c, msg, responses)`, `A23(c, msg, responses)`, `A24(c, msg, responses)`, `A25(c, is_recovery)`, `A26(cid)`, `A27(cid)`, `A28(cid)`, `A29(cid)`, `A3`, `A30(c, is_recovery)`, `A31(c, entry)`, `A32(ensemble, include_bookies, exclude_bookies)`, `A4`, `A5(c, recovery)`, `A6(cid)`, `A7(cid)`, `A8(cid)`, `A9(cid)`
- Operators: `Init`, `Next`, `O1(c, entry_id, bookie)`, `O10`, `O11(fragment_id, fragments)`, `O12(entry_id, fragments)`, `O13(c, entry, ensemble, recovery)`, `O14(add_entry_msg, success)`, `O15(c, ensemble)`, `O16(msg)`, `O17(msg)`, `O18(c, entry_id, ensemble)`, `O19(s, cohort_size)`, `O2`, `O20(cid)`, `O21(confirmed)`, `O22(c, confirmed, lac)`, `O23(op, curr_fragment)`, `O24`, `O25`, `O26`, `O27(c)`, `O28(c, msg, responses)`, `O29(c, op)`, `O3`, `O30`, `O31`, `O32`, `O33(c, responses)`, `O34`, `O35(include_bookies, exclude_bookies)`, `O36(c, pending_op)`, `O37`, `O38`, `O39(c, first_entry_id, new_ensemble)`, `O4`, `O40`, `O41`, `O5`, `O6`, `O7(ensemble, entry_id)`, `O8`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
