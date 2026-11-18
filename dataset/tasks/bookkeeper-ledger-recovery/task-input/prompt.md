# Natural-language formalization task

## Model

Model one replicated append-only ledger over the storage servers `Bookies`,
with multiple `Clients`. `WriteQuorum` is the ensemble size used for normal
writes and `AckQuorum` is the number of confirmations needed to acknowledge an
entry. Bound entry creation by `SendLimit` and outstanding operations by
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
- `"fragments"` and `"curr_fragment"` hold the known fragments as a sequence
  and the current fragment.
- `"pending_add_ops"` holds the set of pending adds.
- `"lap"` and `"lac"` hold the last-add-pushed and last-add-confirmed.
- `"confirmed"` maps each entry id in `1..SendLimit` to the set of bookies
  that confirmed it.
- `"fenced"` holds the bookies that confirmed a fence.
- `"recovery_ensemble"` holds the last fragment ensemble at recovery start.
- `"curr_read_entry"` holds the entry id under a recovery read, or `Nil`.
- `"read_responses"` holds the read-response messages for that entry id.
- `"recovery_phase"` holds the recovery phase: `0` (not started), `1`
  (fencing), or `2` (read and write).
- `"last_recoverable_entry"` holds the last recoverable entry id, or `Nil`.

The initial client record `O20(cid)` has `"id"` equal to `cid`. Its
`"meta_version"`, `"status"`, `"curr_fragment"`, `"curr_read_entry"`, and
`"last_recoverable_entry"` fields are `Nil`. Its `"fragments"` field is the
empty sequence. Its `"pending_add_ops"`, `"fenced"`, `"recovery_ensemble"`,
and `"read_responses"` fields are empty sets. Its `"lap"`, `"lac"`, and
`"recovery_phase"` fields are `0`. Its `"confirmed"` field maps every id in
`1..SendLimit` to the empty set.

`V5` maps each sent message record to a delivery count. The count is `1` for
a deliverable message, `-1` for a lost message, and `0` for a processed or
discarded message. Every message has the fields `"type"`, `"bookie"`, and
`"cid"`. The `"type"` field holds the message-kind constant. The `"bookie"`
field holds the bookie that receives the request or sends the response. The
`"cid"` field holds the client. The other fields depend on the kind:

- An add request also has `"entry"`, `"lac"`, and `"recovery"`. The `"lac"`
  field holds the `"lac"` value of the sending client at send time.
- An add response also has `"entry"`, `"recovery"`, and `"success"`. It copies
  `"bookie"`, `"cid"`, `"entry"`, and `"recovery"` from its request.
- A fencing-read request has no other fields.
- A fencing-read response also has `"lac"`. This field holds the `V3` value of
  the bookie when the bookie replies.
- A recovery-read request also has `"entry_id"` and `"fence"`. Every
  recovery-read request has `"fence"` equal to `TRUE`.
- A recovery-read response also has `"entry"`, `"fence"`, and `"code"`. If the
  bookie stores an entry with the requested id, `"entry"` is that stored entry
  and `"code"` is `OK`. Otherwise, `"entry"` is
  `[id |-> e, data |-> Nil]`, where `e` is the requested id, and `"code"` is
  `NoSuchEntry`. The `"fence"` field copies the request.

Initially, `V8` is `Nil`, `V7` is `0`, `V9` is `0`, and `V6` is the empty
sequence. `V1` maps each bookie to the empty set, `V2` maps each bookie to
`FALSE`, and `V3` maps each bookie to `0`. `V4` maps each client `cid` to
`O20(cid)`. `V5` is the function with an empty domain.

## Communication

Clients broadcast add, fencing-read, recovery-read, and write-back requests to
the relevant bookies. Bookies respond asynchronously. Messages may be delayed
and responses arrive in any order.

- A send step adds only messages that are not yet in the domain of `V5`. If
  one of the messages is already in that domain, the step is disabled.
- A send step chooses the count of each new message independently. Each new
  count is `1` or `-1`. No separate step loses a message.
- A receive step requires a count of `1` and sets that count to `0`.
- A step never sends a message again. A lost message stays at `-1` until an
  ensemble change clears it.

An add request or an add response is receivable when its count is `1` and it
is the earliest of its kind. That is, no other message of the same type with
count `1`, the same `"cid"`, the same `"bookie"`, and the same `"recovery"`
value has a smaller entry id. Every other message kind needs only a count of
`1`.

## Transitions

`Next` is the disjunction of `A1`, `A2`, `A3`, and `A4`, and, for some client
`cid`, of `A9`, `A15`, `A10`, `A11`, `A6`, `A14`, `A8`, `A7`, `A17`, `A12`,
`A16`, `A13`, `A18`, `A28`, `A26`, `A29`, and `A27` applied to `cid`. Each
step changes only the variables that its description names. A client step
changes only the record of its own client in `V4`.

### Bookie steps

- `A1` receives a receivable add request. It is enabled when the bookie is
  not fenced in `V2` or when the request has `"recovery"` equal to `TRUE`. It
  adds the request entry to the bookie set in `V1` and sets the bookie value
  in `V3` to the request `"lac"`. It sends one add response with `"success"`
  equal to `TRUE`.
- `A2` receives a receivable add request with `"recovery"` equal to `FALSE`
  at a fenced bookie. It sends one add response with `"success"` equal to
  `FALSE`. It changes no bookie state.
- `A3` receives a deliverable fencing-read request. It sets the bookie value
  in `V2` to `TRUE` and sends one fencing-read response.
- `A4` receives a deliverable recovery-read request. If the request has
  `"fence"` equal to `TRUE`, it sets the bookie value in `V2` to `TRUE`. It
  sends one recovery-read response.

### Ensemble selection

`A32(ensemble, include_bookies, exclude_bookies)` holds when `ensemble` has
exactly `WriteQuorum` bookies, contains every bookie of `include_bookies`,
contains no bookie of `exclude_bookies`, and differs from the ensemble of
every fragment in `V6`. `A19` holds when some subset of `Bookies` satisfies
`A32`. `O35` returns one fixed subset of `Bookies` that satisfies `A32`. It
makes a deterministic choice over the set of all subsets of `Bookies`. It is
not a nondeterministic choice. `A9`, `A6`, and `A26` always use the result of
`O35`.

### Normal writer steps

- `A9` creates the ledger. It is enabled when `V8` is `Nil` and the client
  `"meta_version"` is `Nil`. Let `f` be
  `[id |-> 1, ensemble |-> O35({}, {}), first_entry_id |-> 1]`. `A9` sets `V8`
  to `STATUS_OPEN`, `V9` to `1`, and `V6` to the sequence `<<f>>`. It sets the
  client `"status"` to `STATUS_OPEN`, `"meta_version"` to `1`, `"fragments"`
  to `<<f>>`, and `"curr_fragment"` to `f`.
- `A15` sends the next entry. It is enabled when the client status is
  `STATUS_OPEN`, `"lap"` minus `"lac"` is at most `InflightLimit - 1`, and
  `"lap" + 1` is at most `SendLimit`. Let `n` be `"lap" + 1`. `A15` sends an
  add request for the entry `[id |-> n, data |-> n]` with `"recovery"` equal
  to `FALSE` to every bookie of the current fragment ensemble. It sets
  `"lap"` to `n`. It adds the pending add
  `[entry |-> [id |-> n, data |-> n], fragment_id |-> i, ensemble |-> E]`,
  where `i` and `E` are the id and ensemble of the current fragment.
- `A10` receives an add response for a client with status `STATUS_OPEN`.
  `A28` does the same for a client with status `STATUS_IN_RECOVERY`. Both use
  the shared step `A25(c, is_recovery)`, with `is_recovery` equal to `FALSE`
  for `A10` and `TRUE` for `A28`. The response must be receivable, must be
  for this client, must have `"recovery"` equal to `is_recovery` and
  `"success"` equal to `TRUE`, and must come from a bookie of the current
  fragment ensemble. The step adds the bookie to the `"confirmed"` set of the
  entry id. Let `m` be the largest id `k` in `1..SendLimit` such that every id
  in `1..k` has at least `AckQuorum` confirmations, or `0` if no such id
  exists. The step sets `"lac"` to `m` if `m` is larger, and otherwise keeps
  it. The step removes each pending add whose entry has at least `AckQuorum`
  confirmations and an id of at most `m`. It sets the response count to `0`.
- `A11` receives a fenced add response for a client with status
  `STATUS_OPEN`. The response must be receivable, must be for this client,
  must have `"recovery"` and `"success"` equal to `FALSE`, and must come from
  a bookie of the current fragment ensemble. `A11` sets the client status to
  `CLIENT_WITHDRAWN` and sets the response count to `0`. It does nothing
  else. A fenced response never causes an ensemble change.
- `A8` closes the ledger. It is enabled when the client status is
  `STATUS_OPEN`, `V8` is `STATUS_OPEN`, and the client `"meta_version"`
  equals `V9`. It sets `V8` to `STATUS_CLOSED`, `V7` to the client `"lac"`,
  and `V9` to `V9 + 1`. It sets the client status to `STATUS_CLOSED` and
  increases the client `"meta_version"` by one.
- `A7` fails to close. It is enabled when the client status is `STATUS_OPEN`
  and `V8` is not `STATUS_OPEN`. It sets the client status to
  `CLIENT_WITHDRAWN` and the client `"meta_version"` to `Nil`.

### Ensemble change

`A6` is enabled for a client with status `STATUS_OPEN` when `V8` is
`STATUS_OPEN`. `A26` is enabled for a client with status
`STATUS_IN_RECOVERY` when `V8` is `STATUS_IN_RECOVERY`. Both use the shared
step `A5(c, recovery)`, with `recovery` equal to `FALSE` for `A6` and `TRUE`
for `A26`.

A bookie has a write timeout when `V5` holds an add request or an add
response with count `-1`, this client, this bookie, and `"recovery"` equal to
`recovery`. Only these lost add messages trigger an ensemble change. `A5`
requires all of these conditions:

- No pending add needs a resend. A pending add needs a resend when its
  `"fragment_id"` or its `"ensemble"` differs from the current fragment.
- For `A6` only, the client `"meta_version"` equals `V9`.
- The failed set `F` is the set of bookies of the current fragment ensemble
  that have a write timeout. `F` is not empty.
- Let `G` be the current fragment ensemble without `F`. `A19(G, F)` holds.

Let `s` be `"lac" + 1`, and let `N` be `O35(G, F)`. `O39(c, s, N)` gives the
new fragment sequence. If `s` equals the `"first_entry_id"` of the current
fragment, `O39` replaces the ensemble of the last fragment with `N`.
Otherwise, it appends `[id |-> L + 1, ensemble |-> N, first_entry_id |-> s]`,
where `L` is the length of the client fragment sequence.

`A5` makes these changes in one step:

- It sets the client `"fragments"` to the new sequence and
  `"curr_fragment"` to the last fragment of that sequence.
- It removes the bookies of `F` from the `"confirmed"` set of every entry id
  of at least `s`.
- If `recovery` is `FALSE`, it sets `V6` to the new sequence, sets `V9` to
  `V9 + 1`, and sets the client `"meta_version"` to the new `V9`.
- If `recovery` is `TRUE`, it changes neither `V6`, `V9`, nor the client
  `"meta_version"`.
- It sets to `0` the count of every add request and add response with count
  `-1`, this client, a bookie in `F`, and `"recovery"` equal to `recovery`.

### Resend steps

`A14` is enabled for a client with status `STATUS_OPEN`. `A29` is enabled
for a client with status `STATUS_IN_RECOVERY`. Both use the shared step
`A30(c, is_recovery)`, with `is_recovery` equal to `FALSE` for `A14` and
`TRUE` for `A29`. The step picks a pending add `op` that needs a resend. No
other pending add with the same `"fragment_id"` and the same `"ensemble"` as
`op` has a smaller entry id. The step sends add requests for the entry of
`op`, with `"recovery"` equal to `is_recovery`, only to the bookies of the
current fragment ensemble that are not in the `"ensemble"` of `op`. It then
sets the `"fragment_id"` and `"ensemble"` of `op` to those of the current
fragment.

`A31(c, entry)` is the shared send part of `A15`.

### Recovery steps

- `A17` starts recovery. It is enabled when the client status is `Nil` and
  `V8` is `STATUS_OPEN` or `STATUS_IN_RECOVERY`. A second client can start
  recovery while `V8` is already `STATUS_IN_RECOVERY`. `A17` sets `V8` to
  `STATUS_IN_RECOVERY` and `V9` to `V9 + 1`. It sets the client status to
  `STATUS_IN_RECOVERY`, `"meta_version"` to the new `V9`, `"recovery_phase"`
  to `1`, `"fragments"` to `V6`, `"curr_fragment"` to the last fragment of
  `V6`, and `"recovery_ensemble"` to the ensemble of that fragment. It sends a
  fencing-read request to every bookie of that ensemble.
- `A12` receives a deliverable fencing-read response for this client. It is
  enabled only when the client `"recovery_phase"` is `1`. Let `x` be the
  larger of the response `"lac"` and the `"first_entry_id"` of the current
  fragment minus one. `A12` adds the bookie to `"fenced"`. It sets `"lac"` to
  `x` if `x` is larger, and it sets `"lap"` to `x` if `x` is larger. It sets
  the response count to `0`.
- `A16` sends recovery reads. It is enabled when the client status is
  `STATUS_IN_RECOVERY` and one of two conditions holds. In the first
  condition, `"recovery_phase"` is `2`, `"last_recoverable_entry"` is `Nil`,
  and `"curr_read_entry"` is `Nil`. In the second condition,
  `"recovery_phase"` is `1` and `O19(s, k)` holds, where `s` is `"fenced"`
  and `k` is the number of bookies in `"recovery_ensemble"`.
  `O19(s, cohort_size)` holds when `s` has at least
  `cohort_size - AckQuorum + 1` members. Let `n` be `"lap" + 1`. `A16` sends
  a recovery-read request for `n` to every bookie of `"recovery_ensemble"`.
  It does not use the current fragment. It sets `"recovery_phase"` to `2`,
  `"curr_read_entry"` to `n`, and `"fenced"` to the empty set.
- `A13` receives a deliverable recovery-read response for this client. It is
  enabled when the client status is `STATUS_IN_RECOVERY`,
  `"recovery_phase"` is `2`, and the id of the response `"entry"` equals
  `"curr_read_entry"`. Let `R` be `"read_responses"` plus the response.
  `O33(c, R)` classifies `R` as follows:
  - `OK` if some response in `R` has code `OK`;
  - otherwise, `NoSuchEntry` if at least `WriteQuorum - AckQuorum + 1`
    responses in `R` have code `NoSuchEntry`;
  - otherwise, `Unknown` if the size of `R` plus the number of bookies of
    `"recovery_ensemble"` with a recovery-read request or response of this
    client at count `-1` equals `WriteQuorum`;
  - otherwise, `NeedMoreResponses`.

  For `NeedMoreResponses`, `A13` sets `"read_responses"` to `R` and the
  response count to `0`. The other three outcomes are decided outcomes. A
  decided outcome is enabled only when no other recovery-read request or
  recovery-read response of this client, with a bookie of
  `"recovery_ensemble"`, has count `1`. A decided outcome sets the received
  response count to `0` and changes no other count.
  - `A23(c, msg, responses)` handles `OK`. It sets `"curr_read_entry"` to
    `Nil`, `"read_responses"` to the empty set, and `"lap"` to `"lap" + 1`.
    It adds the pending add `[entry |-> [id |-> n, data |-> d],
    fragment_id |-> i, ensemble |-> E]`. Here `n` is the old `"lap" + 1`, `d`
    is the `"data"` of the response entry, and `i` and `E` belong to the
    current fragment.
  - `A22(c, msg, responses)` handles `NoSuchEntry`. It sets
    `"curr_read_entry"` to `Nil`, `"read_responses"` and
    `"recovery_ensemble"` to the empty set, and `"last_recoverable_entry"` to
    the response entry id minus one.
  - `A24(c, msg, responses)` handles `Unknown`. It sets the client status to
    `RECOVERY_ABORTED`, `"curr_read_entry"` to `Nil`, and
    `"read_responses"` and `"recovery_ensemble"` to the empty set.
- `A18` writes back an entry. It is enabled when the client status is
  `STATUS_IN_RECOVERY` and `"recovery_phase"` is `2`. It picks the pending
  add with the lowest entry id among the pending adds for which the domain of
  `V5` has no add request with this client, `"recovery"` equal to `TRUE`, and the same
  entry. It sends add requests for that entry, with `"recovery"` equal to
  `TRUE`, to every bookie of the current fragment ensemble. It does not
  change `V4`.
- `A27` closes the ledger after recovery. It is enabled when the client
  `"meta_version"` equals `V9`, `V8` is `STATUS_IN_RECOVERY`, the client
  status is `STATUS_IN_RECOVERY`, `"recovery_phase"` is `2`,
  `"last_recoverable_entry"` is not `Nil`, and `"pending_add_ops"` is empty.
  It sets `V6` to the client `"fragments"`, `V8` to `STATUS_CLOSED`, `V7` to
  `"last_recoverable_entry"`, and `V9` to `V9 + 1`. It sets the client status
  to `STATUS_CLOSED` and increases the client `"meta_version"` by one. No
  step aborts a recovery client because of a metadata race.

`A20` holds when `V8` is `STATUS_CLOSED` and some client has status
`STATUS_CLOSED`. `A21` is the liveness formula in the Fairness section.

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
