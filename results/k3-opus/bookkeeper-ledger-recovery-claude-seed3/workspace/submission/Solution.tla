-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* A model of the Apache BookKeeper protocol for a single ledger.          *)
(*                                                                         *)
(* One ledger is replicated over a set of Bookies.  The ledger metadata     *)
(* (status, ordered fragments with their ensembles, last entry and         *)
(* version) is stored in a metadata store which supports conditional       *)
(* (compare-and-set on version) updates.                                   *)
(*                                                                         *)
(* A client either creates the ledger and writes entries to it (the        *)
(* original writer) or recovers a ledger that some other client left open  *)
(* (the recovery client).  Recovery fences the ledger so that the original *)
(* writer can no longer obtain acknowledgements of entries which recovery  *)
(* may have truncated.                                                     *)
(*                                                                         *)
(* Communication is asynchronous: requests and responses live in a bag of  *)
(* messages, can be delivered in any order and can be delayed forever      *)
(* (which is how bookie/ensemble unavailability is modelled).              *)
(***************************************************************************)
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Bookies,          \* the set of bookies
          Clients,          \* the set of clients
          WriteQuorum,      \* the size of an ensemble used for writes
          AckQuorum,        \* the number of confirmations needed to ack an entry
          SendLimit,        \* the highest entry id the original writer creates
          InflightLimit     \* the maximum number of outstanding add operations

\* Message types
CONSTANTS AddEntryRequestMessage, AddEntryResponseMessage,
          FenceRequestMessage, FenceResponseMessage,
          ReadRequestMessage, ReadResponseMessage

\* Ledger and client statuses
CONSTANTS STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED,
          CLIENT_WITHDRAWN, RECOVERY_ABORTED

\* Miscellaneous values
CONSTANTS Nil,                \* no value
          NoSuchEntry,        \* a negative read result
          Unknown,            \* an inconclusive read result
          OK,                 \* a positive read result
          NeedMoreResponses   \* not enough read responses so far

VARIABLES meta_status,        \* the status of the ledger in the metadata store
          meta_fragments,     \* the ordered sequence of fragments (ensembles)
          meta_last_entry,    \* the last entry of a closed ledger
          meta_version,       \* the version of the metadata
          b_entries,          \* the entries stored by each bookie
          b_fenced,           \* whether the ledger is fenced on each bookie
          b_lac,              \* the last add confirmed known to each bookie
          clients,            \* the state of each client
          messages            \* the bag of in-flight messages

meta_vars   == <<meta_status, meta_fragments, meta_last_entry, meta_version>>
bookie_vars == <<b_entries, b_fenced, b_lac>>
vars        == <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac, clients, messages>>

(***************************************************************************)
(* Generic helpers                                                         *)
(***************************************************************************)

Max(S)  == CHOOSE x \in S : \A y \in S : y <= x
Last(s) == s[Len(s)]

\* The number of copies of msg currently in flight.
MessageCount(msg) == IF msg \in DOMAIN messages THEN messages[msg] ELSE 0

\* Add one copy of each message of the set sends to the bag bag.
BagAdd(bag, sends) ==
    LET dom == (DOMAIN bag) \union sends
    IN [m \in dom |-> (IF m \in DOMAIN bag THEN bag[m] ELSE 0)
                        + (IF m \in sends THEN 1 ELSE 0)]

\* Remove one copy of msg from the bag bag.
BagRemove(bag, msg) ==
    IF bag[msg] <= 1
    THEN [m \in (DOMAIN bag) \ {msg} |-> bag[m]]
    ELSE [bag EXCEPT ![msg] = @ - 1]

\* A message that is available for delivery.
ReceivableMessageOfType(msg, type) ==
    /\ msg \in DOMAIN messages
    /\ messages[msg] > 0
    /\ msg.type = type

SendMessages(msgs)                == messages' = BagAdd(messages, msgs)
ProcessedOneMessage(msg)          == messages' = BagRemove(messages, msg)
ProcessedAndSend(msg, msgs)       == messages' = BagAdd(BagRemove(messages, msg), msgs)

(***************************************************************************)
(* Quorums, fragments and ensembles                                        *)
(***************************************************************************)

\* A set of responses of a cohort covers every possible ack quorum of that
\* cohort exactly when it has more than (cohort_size - AckQuorum) members.
IsQuorumCoverage(s, cohort_size) ==
    Cardinality(s) >= ((cohort_size - AckQuorum) + 1)

\* The fragment of the given sequence of fragments that hosts entry_id.
FragmentOfEntryId(entry_id, fragments) ==
    IF Len(fragments) = 0
    THEN Nil
    ELSE IF Last(fragments).first_entry_id <= entry_id
         THEN Last(fragments)
         ELSE LET i == CHOOSE j \in 1..(Len(fragments) - 1) :
                            /\ fragments[j].first_entry_id <= entry_id
                            /\ fragments[j + 1].first_entry_id > entry_id
              IN fragments[i]

\* An ensemble usable for writes: it has WriteQuorum bookies, keeps the
\* bookies that must be kept, avoids the bookies that must be avoided and
\* differs from every ensemble already used by this ledger.
ValidEnsemble(ensemble, include_bookies, exclude_bookies) ==
    /\ Cardinality(ensemble) = WriteQuorum
    /\ ensemble \intersect exclude_bookies = {}
    /\ include_bookies \subseteq ensemble
    /\ \A i \in DOMAIN meta_fragments : ensemble # meta_fragments[i].ensemble

EnsembleAvailable(include_bookies, exclude_bookies) ==
    \E ensemble \in SUBSET Bookies :
        ValidEnsemble(ensemble, include_bookies, exclude_bookies)

SelectEnsemble(include_bookies, exclude_bookies) ==
    CHOOSE ensemble \in SUBSET Bookies :
        ValidEnsemble(ensemble, include_bookies, exclude_bookies)

\* A new fragment either replaces the last fragment (when no entry of the
\* last fragment has been written yet) or is appended to the fragment list.
UpdatedFragments(fragments, first_entry_id, ensemble) ==
    IF /\ Len(fragments) > 0
       /\ Last(fragments).first_entry_id = first_entry_id
    THEN [fragments EXCEPT ![Len(fragments)] =
             [id            |-> Len(fragments),
              first_entry_id|-> first_entry_id,
              ensemble      |-> ensemble]]
    ELSE Append(fragments,
             [id            |-> Len(fragments) + 1,
              first_entry_id|-> first_entry_id,
              ensemble      |-> ensemble])

(***************************************************************************)
(* Messages                                                                *)
(***************************************************************************)

AddEntryRequests(c, entry, ensemble, recovery) ==
    { [type     |-> AddEntryRequestMessage,
       bookie   |-> b,
       cid      |-> c.id,
       entry    |-> entry,
       lac      |-> c.lac,
       recovery |-> recovery] : b \in ensemble }

AddEntryResponse(req, success) ==
    [type    |-> AddEntryResponseMessage,
     bookie  |-> req.bookie,
     cid     |-> req.cid,
     entry   |-> req.entry,
     success |-> success]

FenceRequests(c, ensemble) ==
    { [type   |-> FenceRequestMessage,
       bookie |-> b,
       cid    |-> c.id] : b \in ensemble }

FenceResponse(req, lac) ==
    [type   |-> FenceResponseMessage,
     bookie |-> req.bookie,
     cid    |-> req.cid,
     lac    |-> lac]

ReadRequests(c, entry_id, ensemble, fence) ==
    { [type     |-> ReadRequestMessage,
       bookie   |-> b,
       cid      |-> c.id,
       entry_id |-> entry_id,
       fence    |-> fence] : b \in ensemble }

ReadResponse(req, code, entry) ==
    [type     |-> ReadResponseMessage,
     bookie   |-> req.bookie,
     cid      |-> req.cid,
     entry_id |-> req.entry_id,
     code     |-> code,
     entry    |-> entry]

(***************************************************************************)
(* Client state helpers                                                    *)
(***************************************************************************)

InitClient(cid) ==
    [id                |-> cid,
     meta_version      |-> Nil,
     meta_fragments    |-> <<>>,
     status            |-> Nil,
     curr_fragment     |-> [id |-> 0, first_entry_id |-> 0, ensemble |-> {}],
     pending_add_ops   |-> {},
     lap               |-> 0,
     lac               |-> 0,
     confirmed         |-> [id \in {} |-> {}],
     fenced            |-> {},
     recovery_ensemble |-> {},
     curr_read_entry   |-> Nil,
     read_responses    |-> {}]

\* Start tracking the acknowledgers of a new entry.
TrackEntry(confirmed, entry_id) ==
    [id \in (DOMAIN confirmed) \union {entry_id} |->
        IF id = entry_id THEN {} ELSE confirmed[id]]

AddedToConfirmed(c, entry_id, bookie) ==
    [c EXCEPT !.confirmed = [@ EXCEPT ![entry_id] = @ \union {bookie}]]

\* Only bookies of the ensemble that hosts an entry can acknowledge it, so an
\* ensemble change discards the acknowledgers that are no longer part of it.
FilteredConfirmed(c, first_entry_id, ensemble) ==
    [id \in DOMAIN c.confirmed |->
        IF id >= first_entry_id
        THEN c.confirmed[id] \intersect ensemble
        ELSE c.confirmed[id]]

FilteredConfirmedClient(c, first_entry_id, ensemble) ==
    [c EXCEPT !.confirmed = FilteredConfirmed(c, first_entry_id, ensemble)]

EntryIsConfirmed(c, entry_id) == Cardinality(c.confirmed[entry_id]) >= AckQuorum

\* An entry is acknowledged to the application (and the last add confirmed
\* advances to it) only once every preceding entry is confirmed too.
AdvancedLac(c) ==
    LET candidates == {n \in c.lac..c.lap :
                          \A id \in (c.lac + 1)..n : EntryIsConfirmed(c, id)}
    IN Max(candidates)

\* Confirm the contiguous prefix of confirmed entries and complete their
\* pending add operations.
AckEntries(c) ==
    LET new_lac == AdvancedLac(c)
    IN [c EXCEPT !.lac             = new_lac,
                 !.pending_add_ops = {op \in c.pending_add_ops :
                                          op.entry.id > new_lac}]

PendingOp(c, entry) ==
    [entry       |-> entry,
     fragment_id |-> c.curr_fragment.id,
     ensemble    |-> c.curr_fragment.ensemble]

\* An add operation has to be sent again when the fragment it was sent to has
\* been superseded.  A new fragment either takes a new id or, when it replaces
\* the last fragment, keeps the id but takes a different ensemble.
NeedsResend(op, curr_fragment) ==
    \/ op.fragment_id # curr_fragment.id
    \/ op.ensemble # curr_fragment.ensemble

(***************************************************************************)
(* Recovery read helpers                                                   *)
(***************************************************************************)

PositiveResponses(responses) == {r \in responses : r.code = OK}
NegativeResponses(responses) == {r \in responses : r.code = NoSuchEntry}

\* The outcome of the responses received so far for the entry being read by
\* a recovery client.  One positive response is enough to recover the entry,
\* enough negative responses make the entry (and every following entry)
\* unrecoverable, everything else means that more responses are needed.
ReadStatus(c, responses) ==
    IF PositiveResponses(responses) # {}
    THEN OK
    ELSE IF IsQuorumCoverage({r.bookie : r \in NegativeResponses(responses)},
                             Cardinality(c.recovery_ensemble))
         THEN NoSuchEntry
         ELSE IF Cardinality(responses) = Cardinality(c.recovery_ensemble)
              THEN Unknown
              ELSE NeedMoreResponses

ReadEntry(c, responses) ==
    LET r == CHOOSE resp \in PositiveResponses(responses) : TRUE
    IN r.entry

(***************************************************************************)
(* Initial state                                                           *)
(***************************************************************************)

Init ==
    /\ meta_status    = Nil
    /\ meta_fragments = <<>>
    /\ meta_last_entry = 0
    /\ meta_version   = 0
    /\ b_entries      = [b \in Bookies |-> {}]
    /\ b_fenced       = [b \in Bookies |-> FALSE]
    /\ b_lac          = [b \in Bookies |-> 0]
    /\ clients        = [cid \in Clients |-> InitClient(cid)]
    /\ messages       = [m \in {} |-> 0]

(***************************************************************************)
(* Bookie actions                                                          *)
(*                                                                         *)
(* Bookies answer requests asynchronously.  A normal add is only accepted   *)
(* while the ledger is not fenced on that bookie, a recovery add is always  *)
(* accepted.  Fencing reads and recovery reads fence the ledger before      *)
(* replying, so that a negative answer can never become positive later on.  *)
(***************************************************************************)

BookieSendsAddConfirmedResponse ==
    /\ \E msg \in DOMAIN messages :
        /\ ReceivableMessageOfType(msg, AddEntryRequestMessage)
        /\ \/ b_fenced[msg.bookie] = FALSE
           \/ msg.recovery = TRUE
        /\ b_entries' = [b_entries EXCEPT ![msg.bookie] = @ \union {msg.entry}]
        /\ b_lac' = [b_lac EXCEPT ![msg.bookie] =
                        IF msg.lac > @ THEN msg.lac ELSE @]
        /\ ProcessedAndSend(msg, {AddEntryResponse(msg, TRUE)})
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                   b_fenced, clients>>

BookieSendsAddFencedResponse ==
    /\ \E msg \in DOMAIN messages :
        /\ ReceivableMessageOfType(msg, AddEntryRequestMessage)
        /\ msg.recovery = FALSE
        /\ b_fenced[msg.bookie] = TRUE
        /\ ProcessedAndSend(msg, {AddEntryResponse(msg, FALSE)})
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                   bookie_vars, clients>>

BookieSendsFencingReadLacResponse ==
    /\ \E msg \in DOMAIN messages :
        /\ ReceivableMessageOfType(msg, FenceRequestMessage)
        /\ b_fenced' = [b_fenced EXCEPT ![msg.bookie] = TRUE]
        /\ ProcessedAndSend(msg, {FenceResponse(msg, b_lac[msg.bookie])})
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                   b_entries, b_lac, clients>>

BookieSendsReadResponse ==
    /\ \E msg \in DOMAIN messages :
        /\ ReceivableMessageOfType(msg, ReadRequestMessage)
        /\ b_fenced' = [b_fenced EXCEPT ![msg.bookie] =
                            IF msg.fence THEN TRUE ELSE @]
        /\ LET stored == {e \in b_entries[msg.bookie] : e.id = msg.entry_id}
           IN ProcessedAndSend(msg,
                {IF stored = {}
                 THEN ReadResponse(msg, NoSuchEntry, Nil)
                 ELSE ReadResponse(msg, OK, CHOOSE e \in stored : TRUE)})
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                   b_entries, b_lac, clients>>

(***************************************************************************)
(* Client actions                                                          *)
(***************************************************************************)

\* A client creates the ledger, choosing a first ensemble, and becomes the
\* original writer of that ledger.
ClientCreatesLedger(cid) ==
    /\ meta_status = Nil
    /\ clients[cid].status = Nil
    /\ \E ensemble \in SUBSET Bookies :
        /\ ValidEnsemble(ensemble, {}, {})
        /\ LET fragment == [id             |-> 1,
                            first_entry_id |-> 1,
                            ensemble       |-> ensemble]
           IN /\ meta_status'    = STATUS_OPEN
              /\ meta_fragments' = <<fragment>>
              /\ meta_version'   = 1
              /\ clients' = [clients EXCEPT ![cid] =
                    [@ EXCEPT !.status         = STATUS_OPEN,
                              !.meta_version   = 1,
                              !.meta_fragments = <<fragment>>,
                              !.curr_fragment  = fragment]]
    /\ UNCHANGED <<meta_last_entry, b_entries, b_fenced, b_lac, messages>>

\* The original writer pipelines the next entry to its current ensemble.
ClientSendsAddEntryRequests(cid) ==
    LET c == clients[cid]
    IN /\ c.status = STATUS_OPEN
       /\ c.lap < SendLimit
       /\ Cardinality(c.pending_add_ops) < InflightLimit
       /\ LET entry_id == c.lap + 1
              entry    == [id |-> entry_id, data |-> entry_id]
          IN /\ clients' = [clients EXCEPT ![cid] =
                    [@ EXCEPT !.lap             = entry_id,
                              !.pending_add_ops = @ \union {PendingOp(c, entry)},
                              !.confirmed       = TrackEntry(c.confirmed, entry_id)]]
             /\ SendMessages(AddEntryRequests(c, entry, c.curr_fragment.ensemble,
                                              c.status = STATUS_IN_RECOVERY))
       /\ UNCHANGED <<meta_vars, bookie_vars>>

\* A client registers a successful add and, when the entry has reached the
\* ack quorum, acknowledges the contiguous prefix of confirmed entries.
ClientReceivesAddConfirmedResponse(cid) ==
    LET c == clients[cid]
    IN /\ c.status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
       /\ \E msg \in DOMAIN messages :
            /\ ReceivableMessageOfType(msg, AddEntryResponseMessage)
            /\ msg.cid = cid
            /\ msg.success = TRUE
            /\ msg.entry.id \in DOMAIN c.confirmed
            /\ msg.bookie \in c.curr_fragment.ensemble
            /\ clients' = [clients EXCEPT ![cid] =
                    AckEntries(AddedToConfirmed(c, msg.entry.id, msg.bookie))]
            /\ ProcessedOneMessage(msg)
       /\ UNCHANGED <<meta_vars, bookie_vars>>

(***************************************************************************)
(* An ensemble change replaces the bookies that cannot serve the writes of  *)
(* the client any more.  It is a conditional metadata update: when the      *)
(* client no longer holds the current metadata version it loses the race    *)
(* and withdraws (or, for a recovery client, aborts the recovery).          *)
(***************************************************************************)
ChangeEnsemble(c, exclude_bookies, is_recovery) ==
    LET expected_status == IF is_recovery THEN STATUS_IN_RECOVERY ELSE STATUS_OPEN
    IN \/ /\ meta_version = c.meta_version
          /\ meta_status = expected_status
          /\ EnsembleAvailable(c.curr_fragment.ensemble \ exclude_bookies,
                               exclude_bookies)
          /\ LET first_entry_id == c.lac + 1
                 new_ensemble   == SelectEnsemble(
                                      c.curr_fragment.ensemble \ exclude_bookies,
                                      exclude_bookies)
                 new_fragments  == UpdatedFragments(meta_fragments,
                                                    first_entry_id, new_ensemble)
             IN /\ meta_fragments' = new_fragments
                /\ meta_version'   = meta_version + 1
                /\ clients' = [clients EXCEPT ![c.id] =
                      [FilteredConfirmedClient(c, first_entry_id, new_ensemble)
                         EXCEPT !.meta_version   = meta_version + 1,
                                !.meta_fragments = new_fragments,
                                !.curr_fragment  = Last(new_fragments)]]
          /\ UNCHANGED <<meta_status, meta_last_entry>>
       \/ /\ \/ meta_version # c.meta_version
             \/ meta_status # expected_status
          /\ clients' = [clients EXCEPT ![c.id].status =
                            IF is_recovery THEN RECOVERY_ABORTED ELSE CLIENT_WITHDRAWN]
          /\ UNCHANGED meta_vars

\* The original writer is told that the ledger has been fenced: some other
\* client is recovering it.  It reacts as it does to any failed write, by
\* trying to change the ensemble, which loses the metadata race.
ClientReceivesAddFencedResponse(cid) ==
    LET c == clients[cid]
    IN /\ c.status = STATUS_OPEN
       /\ \E msg \in DOMAIN messages :
            /\ ReceivableMessageOfType(msg, AddEntryResponseMessage)
            /\ msg.cid = cid
            /\ msg.success = FALSE
            /\ msg.entry.id \in DOMAIN c.confirmed
            /\ msg.bookie \in c.curr_fragment.ensemble
            /\ ChangeEnsemble(c, {msg.bookie}, FALSE)
            /\ ProcessedOneMessage(msg)
       /\ UNCHANGED bookie_vars

\* A bookie of the current ensemble does not complete a pending add: the
\* client replaces it with another bookie.
ClientChangesEnsemble(cid) ==
    LET c == clients[cid]
    IN /\ c.status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
       /\ \E op \in c.pending_add_ops :
            \E failed \in c.curr_fragment.ensemble \ c.confirmed[op.entry.id] :
                ChangeEnsemble(c, {failed}, c.status = STATUS_IN_RECOVERY)
       /\ UNCHANGED <<bookie_vars, messages>>

\* A pending add that targeted a superseded fragment is sent again, in entry
\* order, to the bookies of the current ensemble that have not stored it.
ClientResendsPendingAddOp(cid) ==
    LET c == clients[cid]
    IN /\ c.status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
       /\ \E op \in c.pending_add_ops :
            /\ NeedsResend(op, c.curr_fragment)
            /\ \A op2 \in c.pending_add_ops :
                   NeedsResend(op2, c.curr_fragment) => op.entry.id <= op2.entry.id
            /\ clients' = [clients EXCEPT ![cid] =
                    [@ EXCEPT !.pending_add_ops =
                        (@ \ {op}) \union {PendingOp(c, op.entry)}]]
            /\ SendMessages(AddEntryRequests(c, op.entry,
                    c.curr_fragment.ensemble \ c.confirmed[op.entry.id],
                    c.status = STATUS_IN_RECOVERY))
       /\ UNCHANGED <<meta_vars, bookie_vars>>

\* The original writer closes the ledger at its last add confirmed.  This is
\* only possible while it still holds the current metadata version.
ClientClosesLedgerSuccess(cid) ==
    LET c == clients[cid]
    IN /\ c.status = STATUS_OPEN
       /\ c.meta_version = meta_version
       /\ meta_status = STATUS_OPEN
       /\ meta_status'     = STATUS_CLOSED
       /\ meta_last_entry' = c.lac
       /\ meta_version'    = meta_version + 1
       /\ clients' = [clients EXCEPT ![cid] =
              [@ EXCEPT !.status       = STATUS_CLOSED,
                        !.meta_version = meta_version + 1]]
       /\ UNCHANGED <<meta_fragments, bookie_vars, messages>>

\* The original writer cannot close the ledger because its metadata view is
\* stale: another client has started to recover the ledger.
ClientClosesLedgerFail(cid) ==
    LET c == clients[cid]
    IN /\ c.status = STATUS_OPEN
       /\ \/ c.meta_version # meta_version
          \/ meta_status # STATUS_OPEN
       /\ clients' = [clients EXCEPT ![cid].status = CLIENT_WITHDRAWN]
       /\ UNCHANGED <<meta_vars, bookie_vars, messages>>

(***************************************************************************)
(* Recovery                                                                *)
(*                                                                         *)
(* A recovery client atomically marks the open ledger as in recovery and    *)
(* sends a fencing LAC read to the write quorum of the last fragment.  All  *)
(* entries below the first entry of the last fragment were acknowledged     *)
(* before that fragment was created, so recovery starts from there.         *)
(***************************************************************************)

ClientStartsRecovery(cid) ==
    LET c == clients[cid]
    IN /\ c.status = Nil
       /\ meta_status = STATUS_OPEN
       /\ meta_status'  = STATUS_IN_RECOVERY
       /\ meta_version' = meta_version + 1
       /\ LET last_fragment == Last(meta_fragments)
              start         == last_fragment.first_entry_id - 1
          IN /\ clients' = [clients EXCEPT ![cid] =
                    [@ EXCEPT !.status            = STATUS_IN_RECOVERY,
                              !.meta_version      = meta_version + 1,
                              !.meta_fragments    = meta_fragments,
                              !.curr_fragment     = last_fragment,
                              !.recovery_ensemble = last_fragment.ensemble,
                              !.lap               = start,
                              !.lac               = start]]
             /\ SendMessages(FenceRequests(c, last_fragment.ensemble))
       /\ UNCHANGED <<meta_fragments, meta_last_entry, bookie_vars>>

\* The recovery client collects fencing responses until they cover every
\* possible ack quorum of the fragment being recovered, taking the highest
\* last add confirmed it has seen.
ClientReceivesFencingReadLacResponse(cid) ==
    LET c == clients[cid]
    IN /\ c.status = STATUS_IN_RECOVERY
       /\ ~IsQuorumCoverage(c.fenced, Cardinality(c.recovery_ensemble))
       /\ \E msg \in DOMAIN messages :
            /\ ReceivableMessageOfType(msg, FenceResponseMessage)
            /\ msg.cid = cid
            /\ msg.bookie \in c.recovery_ensemble
            /\ msg.bookie \notin c.fenced
            /\ clients' = [clients EXCEPT ![cid] =
                    [@ EXCEPT !.fenced = @ \union {msg.bookie},
                              !.lac    = IF msg.lac > c.lac THEN msg.lac ELSE c.lac,
                              !.lap    = IF msg.lac > c.lap THEN msg.lac ELSE c.lap]]
            /\ ProcessedOneMessage(msg)
       /\ UNCHANGED <<meta_vars, bookie_vars>>

\* Once fencing is complete the recovery client reads the entries of the
\* fragment being recovered, one after the other.  These reads fence too.
ClientSendsRecoveryReadRequests(cid) ==
    LET c == clients[cid]
    IN /\ c.status = STATUS_IN_RECOVERY
       /\ IsQuorumCoverage(c.fenced, Cardinality(c.recovery_ensemble))
       /\ c.curr_read_entry = Nil
       /\ c.lap <= SendLimit
       /\ Cardinality(c.pending_add_ops) < InflightLimit
       /\ LET entry_id == c.lap + 1
          IN /\ clients' = [clients EXCEPT ![cid] =
                    [@ EXCEPT !.curr_read_entry = entry_id,
                              !.read_responses  = {}]]
             /\ SendMessages(ReadRequests(c, entry_id, c.recovery_ensemble, TRUE))
       /\ UNCHANGED <<meta_vars, bookie_vars>>

ClientReceivesRecoveryReadResponse(cid) ==
    LET c == clients[cid]
    IN /\ c.status = STATUS_IN_RECOVERY
       /\ c.curr_read_entry # Nil
       /\ \E msg \in DOMAIN messages :
            /\ ReceivableMessageOfType(msg, ReadResponseMessage)
            /\ msg.cid = cid
            /\ msg.entry_id = c.curr_read_entry
            /\ msg.bookie \in c.recovery_ensemble
            /\ ~\E r \in c.read_responses : r.bookie = msg.bookie
            /\ clients' = [clients EXCEPT ![cid] =
                    [@ EXCEPT !.read_responses = @ \union
                        {[bookie |-> msg.bookie,
                          code   |-> msg.code,
                          entry  |-> msg.entry]}]]
            /\ ProcessedOneMessage(msg)
       /\ UNCHANGED <<meta_vars, bookie_vars>>

\* A positive read response makes the entry recoverable: the recovery client
\* writes it back, using the same acknowledgement machinery as a writer.
ClientWritesBackEntry(cid) ==
    LET c == clients[cid]
    IN /\ c.status = STATUS_IN_RECOVERY
       /\ c.curr_read_entry # Nil
       /\ ReadStatus(c, c.read_responses) = OK
       /\ LET entry == ReadEntry(c, c.read_responses)
          IN /\ clients' = [clients EXCEPT ![cid] =
                    [@ EXCEPT !.lap             = entry.id,
                              !.pending_add_ops = @ \union {PendingOp(c, entry)},
                              !.confirmed       = TrackEntry(c.confirmed, entry.id),
                              !.curr_read_entry = Nil,
                              !.read_responses  = {}]]
             /\ SendMessages(AddEntryRequests(c, entry,
                                              c.curr_fragment.ensemble, TRUE))
       /\ UNCHANGED <<meta_vars, bookie_vars>>

\* Enough negative read responses show that the entry being read can never be
\* recovered: recovery closes the ledger at the preceding entry, again with a
\* conditional metadata update.
RecoveryClientClosesLedger(cid) ==
    LET c == clients[cid]
    IN /\ c.status = STATUS_IN_RECOVERY
       /\ c.curr_read_entry # Nil
       /\ ReadStatus(c, c.read_responses) = NoSuchEntry
       /\ c.pending_add_ops = {}
       /\ \/ /\ meta_version = c.meta_version
             /\ meta_status = STATUS_IN_RECOVERY
             /\ meta_status'     = STATUS_CLOSED
             /\ meta_last_entry' = c.lac
             /\ meta_version'    = meta_version + 1
             /\ clients' = [clients EXCEPT ![cid] =
                    [@ EXCEPT !.status          = STATUS_CLOSED,
                              !.meta_version    = meta_version + 1,
                              !.curr_read_entry = Nil,
                              !.read_responses  = {}]]
             /\ UNCHANGED meta_fragments
          \/ /\ \/ meta_version # c.meta_version
                \/ meta_status # STATUS_IN_RECOVERY
             /\ clients' = [clients EXCEPT ![cid].status = RECOVERY_ABORTED]
             /\ UNCHANGED meta_vars
       /\ UNCHANGED <<bookie_vars, messages>>

(***************************************************************************)
(* The next state relation                                                 *)
(***************************************************************************)

Next ==
    \/ \E cid \in Clients :
        \/ ClientCreatesLedger(cid)
        \/ ClientSendsAddEntryRequests(cid)
        \/ ClientReceivesAddConfirmedResponse(cid)
        \/ ClientReceivesAddFencedResponse(cid)
        \/ ClientChangesEnsemble(cid)
        \/ ClientResendsPendingAddOp(cid)
        \/ ClientClosesLedgerSuccess(cid)
        \/ ClientClosesLedgerFail(cid)
        \/ ClientStartsRecovery(cid)
        \/ ClientReceivesFencingReadLacResponse(cid)
        \/ ClientSendsRecoveryReadRequests(cid)
        \/ ClientReceivesRecoveryReadResponse(cid)
        \/ ClientWritesBackEntry(cid)
        \/ RecoveryClientClosesLedger(cid)
    \/ BookieSendsAddConfirmedResponse
    \/ BookieSendsAddFencedResponse
    \/ BookieSendsFencingReadLacResponse
    \/ BookieSendsReadResponse

Spec == Init /\ [][Next]_vars

(***************************************************************************)
(* Type invariant                                                          *)
(***************************************************************************)

Statuses == {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED,
             CLIENT_WITHDRAWN, RECOVERY_ABORTED}

IsEntryOk(e) ==
    /\ e.id \in Nat
    /\ e.id >= 1
    /\ e.data = e.id

IsFragmentOk(f) ==
    /\ f.id \in Nat
    /\ f.first_entry_id \in Nat
    /\ f.ensemble \subseteq Bookies

IsFragmentSeqOk(fragments) ==
    \A i \in DOMAIN fragments :
        /\ IsFragmentOk(fragments[i])
        /\ fragments[i].id = i
        /\ i > 1 => fragments[i - 1].first_entry_id <= fragments[i].first_entry_id

IsClientOk(c) ==
    /\ c.id \in Clients
    /\ \/ c.meta_version = Nil
       \/ c.meta_version \in Nat
    /\ IsFragmentSeqOk(c.meta_fragments)
    /\ c.status \in Statuses
    /\ IsFragmentOk(c.curr_fragment)
    /\ \A op \in c.pending_add_ops :
        /\ IsEntryOk(op.entry)
        /\ op.fragment_id \in Nat
        /\ op.ensemble \subseteq Bookies
    /\ c.lap \in Nat
    /\ c.lac \in Nat
    /\ c.lac <= c.lap
    /\ \A id \in DOMAIN c.confirmed :
        /\ id \in Nat
        /\ c.confirmed[id] \subseteq Bookies
    /\ c.fenced \subseteq Bookies
    /\ c.recovery_ensemble \subseteq Bookies
    /\ \/ c.curr_read_entry = Nil
       \/ c.curr_read_entry \in Nat
    /\ \A r \in c.read_responses :
        /\ r.bookie \in Bookies
        /\ r.code \in {OK, NoSuchEntry}

IsMessageOk(m) ==
    /\ m.bookie \in Bookies
    /\ m.cid \in Clients
    /\ m.type \in {AddEntryRequestMessage, AddEntryResponseMessage,
                   FenceRequestMessage, FenceResponseMessage,
                   ReadRequestMessage, ReadResponseMessage}
    /\ m.type = AddEntryRequestMessage =>
            /\ IsEntryOk(m.entry)
            /\ m.lac \in Nat
            /\ m.recovery \in BOOLEAN
    /\ m.type = AddEntryResponseMessage =>
            /\ IsEntryOk(m.entry)
            /\ m.success \in BOOLEAN
    /\ m.type = FenceResponseMessage => m.lac \in Nat
    /\ m.type = ReadRequestMessage =>
            /\ m.entry_id \in Nat
            /\ m.fence \in BOOLEAN
    /\ m.type = ReadResponseMessage =>
            /\ m.entry_id \in Nat
            /\ m.code \in {OK, NoSuchEntry}
            /\ m.code = OK => IsEntryOk(m.entry)

TypeOK ==
    /\ meta_status \in {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED}
    /\ IsFragmentSeqOk(meta_fragments)
    /\ meta_last_entry \in Nat
    /\ meta_version \in Nat
    /\ \A b \in Bookies :
        /\ \A e \in b_entries[b] : IsEntryOk(e)
        /\ b_fenced[b] \in BOOLEAN
        /\ b_lac[b] \in Nat
    /\ \A cid \in Clients : IsClientOk(clients[cid])
    /\ \A m \in DOMAIN messages :
        /\ IsMessageOk(m)
        /\ messages[m] \in Nat
        /\ messages[m] > 0

(***************************************************************************)
(* Safety properties                                                       *)
(***************************************************************************)

\* A client that holds the current version of the metadata must hold the
\* same metadata as the metadata store.
NoDivergenceBetweenClientAndMetaData ==
    \/ meta_status = Nil
    \/ \A cid \in Clients :
        clients[cid].meta_version = meta_version =>
            clients[cid].meta_fragments = meta_fragments

\* The bookies of the ensemble that hosts the entry which store the entry.
CopiesOfEntry(entry_id) ==
    LET fragment == FragmentOfEntryId(entry_id, meta_fragments)
    IN IF fragment = Nil
       THEN {}
       ELSE {b \in fragment.ensemble : \E e \in b_entries[b] : e.id = entry_id}

\* An entry that a client still has in flight is about to be (re)written to
\* the ensemble that hosts it.
EntryIsInFlight(entry_id) ==
    \E cid \in Clients :
        \E op \in clients[cid].pending_add_ops : op.entry.id = entry_id

\* An entry that a recovery client has not replayed yet is re-replicated to
\* the ensemble that hosts it before that client can acknowledge it or close
\* the ledger.  While a recovery client replaces a bookie of the fragment it
\* is replaying, the entries it has not reached yet may hold fewer copies in
\* the new ensemble than they held in the one it replaced.
EntryIsBeingRecovered(entry_id) ==
    \E cid \in Clients :
        /\ clients[cid].status = STATUS_IN_RECOVERY
        /\ entry_id > clients[cid].lac

\* An entry is readable when the copies held by the ensemble that hosts it
\* intersect every set of bookies that could make a read conclude that the
\* entry does not exist, that is, when at least AckQuorum bookies of that
\* ensemble store it.  A closed ledger additionally makes every entry beyond
\* its last entry unreadable, and that part of the property holds even while
\* a recovery is in progress.
EntryIsReadable(entry_id) ==
    /\ meta_status = STATUS_CLOSED => entry_id <= meta_last_entry
    /\ \/ Cardinality(CopiesOfEntry(entry_id)) >= AckQuorum
       \/ EntryIsInFlight(entry_id)
       \/ EntryIsBeingRecovered(entry_id)

\* Every entry that was acknowledged to an application remains readable, no
\* matter what fencing, ensemble changes, recovery or closing happened after
\* the acknowledgement.
AllAckedEntriesAreReadable ==
    \A cid \in Clients :
        \A entry_id \in 1..clients[cid].lac : EntryIsReadable(entry_id)

Inv == /\ TypeOK
       /\ NoDivergenceBetweenClientAndMetaData
       /\ AllAckedEntriesAreReadable

(***************************************************************************)
(* Liveness                                                                *)
(*                                                                         *)
(* Eventually no client is still writing to or recovering the ledger.  The  *)
(* specification above has no fairness, so this is only a statement of the  *)
(* condition itself.                                                       *)
(***************************************************************************)

Liveness ==
    <>[](\A cid \in Clients :
            clients[cid].status \notin {STATUS_OPEN, STATUS_IN_RECOVERY})

=================================================================================
