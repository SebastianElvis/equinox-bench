-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* A model of the Apache BookKeeper replication protocol for a single      *)
(* ledger.                                                                 *)
(*                                                                         *)
(* One ledger is replicated over a set of Bookies.  A ledger is written by  *)
(* a single writer (the client that created it) and can be recovered       *)
(* (fenced, read back, written back and closed) by another client.  The    *)
(* ledger metadata (status, ordered fragments with their ensembles, the    *)
(* final entry id and a version) is held in a store which supports a       *)
(* compare-and-swap on the version.  It is that versioning that serializes *)
(* the concurrent metadata operations of the original writer and of a      *)
(* recovery client.                                                        *)
(*                                                                         *)
(* WriteQuorum is the size of an ensemble (there is no striping in this    *)
(* model - every entry of a fragment is sent to every bookie of the        *)
(* fragment ensemble) and AckQuorum is the number of positive responses    *)
(* needed before an entry is acknowledged to the application.              *)
(*                                                                         *)
(* The number of entries the original writer creates is bounded by         *)
(* SendLimit and the number of operations a client may have outstanding is *)
(* bounded by InflightLimit.  Entry ids start at 1, the last-add-confirmed *)
(* (lac) starts at 0.                                                      *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets, Sequences, TLC

CONSTANTS Bookies,               \* the set of bookies
          Clients,               \* the set of clients
          WriteQuorum,           \* the size of an ensemble
          AckQuorum,             \* the number of confirmations needed
          SendLimit,             \* the number of entries the writer creates
          InflightLimit          \* the number of concurrent operations

CONSTANTS AddEntryRequestMessage,
          AddEntryResponseMessage,
          FenceRequestMessage,
          FenceResponseMessage,
          ReadRequestMessage,
          ReadResponseMessage

CONSTANTS STATUS_OPEN,           \* ledger/client statuses
          STATUS_IN_RECOVERY,
          STATUS_CLOSED,
          CLIENT_WITHDRAWN,      \* a client that lost a metadata race
          RECOVERY_ABORTED       \* a recovery client that lost a metadata race

CONSTANTS Nil,                   \* the empty value
          NoSuchEntry,           \* a negative read response
          Unknown,               \* an inconclusive read
          OK,                    \* a positive read response
          NeedMoreResponses      \* not enough read responses yet

VARIABLES meta_status,           \* the ledger status in the metadata store
          meta_fragments,        \* the ordered fragments of the ledger
          meta_last_entry,       \* the final entry of a closed ledger
          meta_version,          \* the metadata version (for CAS)
          b_entries,             \* the entries stored by each bookie
          b_fenced,              \* whether the ledger is fenced on a bookie
          b_lac,                 \* the last-add-confirmed known to a bookie
          clients,               \* the state of each client
          messages               \* the messages in flight (a bag)

meta_vars   == <<meta_status, meta_fragments, meta_last_entry, meta_version>>
bookie_vars == <<b_entries, b_fenced, b_lac>>
vars        == <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac, clients, messages>>

\* The two phases of a recovery client
FencingPhase   == 1
ReadWritePhase == 2

Max(a, b) == IF a > b THEN a ELSE b

(***************************************************************************)
(* Message passing.  messages is a bag: a function from a message to the   *)
(* number of copies of that message which are in flight.  Messages are     *)
(* never lost but they may be delayed for ever and they are received in    *)
(* any order.                                                              *)
(***************************************************************************)
NoMessages == [x \in {} |-> 0]

WithMessages(msgs, bag) ==                                             \* O24
    [m \in (DOMAIN bag) \union msgs |->
        (IF m \in DOMAIN bag THEN bag[m] ELSE 0)
      + (IF m \in msgs THEN 1 ELSE 0)]

WithoutMessage(msg, bag) ==                                            \* O25
    IF /\ msg \in DOMAIN bag
       /\ bag[msg] > 1
    THEN [bag EXCEPT ![msg] = @ - 1]
    ELSE [m \in (DOMAIN bag) \ {msg} |-> bag[m]]

SendMessages(msgs)     == messages' = WithMessages(msgs, messages)
ProcessedMessage(msg)  == messages' = WithoutMessage(msg, messages)
MessageProcessed(msg, responses) ==
    messages' = WithMessages(responses, WithoutMessage(msg, messages))

ReceivableMessageOfType(msg, type) ==                                  \* O26
    /\ msg \in DOMAIN messages
    /\ messages[msg] > 0
    /\ msg.type = type

(***************************************************************************)
(* Message constructors.                                                   *)
(***************************************************************************)
AddEntryRequests(c, entry, bookies, recovery) ==                       \* O13
    { [type     |-> AddEntryRequestMessage,
       bookie   |-> b,
       cid      |-> c.id,
       entry    |-> entry,
       lac      |-> c.lac,
       recovery |-> recovery] : b \in bookies }

AddEntryResponse(add_entry_msg, success) ==                            \* O14
    [type     |-> AddEntryResponseMessage,
     bookie   |-> add_entry_msg.bookie,
     cid      |-> add_entry_msg.cid,
     entry    |-> add_entry_msg.entry,
     recovery |-> add_entry_msg.recovery,
     success  |-> success]

FenceRequests(c, bookies) ==
    { [type   |-> FenceRequestMessage,
       bookie |-> b,
       cid    |-> c.id] : b \in bookies }

FenceResponse(msg, lac) ==                                             \* O16
    [type   |-> FenceResponseMessage,
     bookie |-> msg.bookie,
     cid    |-> msg.cid,
     lac    |-> lac]

ReadRequests(c, entry_id, bookies) ==
    { [type     |-> ReadRequestMessage,
       bookie   |-> b,
       cid      |-> c.id,
       entry_id |-> entry_id,
       fence    |-> TRUE] : b \in bookies }

ReadResponse(msg, entry, code) ==                                      \* O17
    [type     |-> ReadResponseMessage,
     bookie   |-> msg.bookie,
     cid      |-> msg.cid,
     entry_id |-> msg.entry_id,
     entry    |-> entry,
     code     |-> code]

(***************************************************************************)
(* Entries, ensembles and fragments.                                       *)
(***************************************************************************)
EntryIds  == 1..SendLimit
Entries   == [id : EntryIds, data : EntryIds]
Ensembles == { ensemble \in SUBSET Bookies : Cardinality(ensemble) = WriteQuorum }

\* the number of copies of an entry that guarantee that the entry can be
\* read from any subset of the ensemble which is large enough to have
\* acknowledged it
ReadableCopies == (WriteQuorum - AckQuorum) + 1

FragmentType == [id : Nat, ensemble : Ensembles, first_entry_id : Nat]

Last(seq) == seq[Len(seq)]

\* the index of the fragment that holds entry_id
FragmentIdxOf(entry_id, fragments) ==                                  \* O11
    CHOOSE i \in 1..Len(fragments) :
        /\ fragments[i].first_entry_id <= entry_id
        /\ \/ i = Len(fragments)
           \/ fragments[i + 1].first_entry_id > entry_id

FragmentOf(entry_id, fragments) ==                                     \* O12
    fragments[FragmentIdxOf(entry_id, fragments)]

\* an ensemble of WriteQuorum bookies that keeps include_bookies and avoids
\* exclude_bookies must exist for an ensemble change to be possible
EnsembleAvailable(include_bookies, exclude_bookies) ==                 \* O35
    \E ensemble \in Ensembles :
        /\ include_bookies \subseteq ensemble
        /\ ensemble \intersect exclude_bookies = {}

IsValidEnsemble(ensemble, include_bookies, exclude_bookies) ==
    /\ ensemble \in Ensembles
    /\ include_bookies \subseteq ensemble
    /\ ensemble \intersect exclude_bookies = {}

(***************************************************************************)
(* Client state.                                                           *)
(***************************************************************************)
InitClient(cid) ==
    [id                     |-> cid,
     meta_version           |-> Nil,
     meta_fragments         |-> <<>>,
     status                 |-> Nil,
     curr_fragment          |-> Nil,
     pending_add_ops        |-> {},
     lap                    |-> 0,
     lac                    |-> 0,
     confirmed              |-> [id \in {} |-> {}],
     fenced                 |-> {},
     failed_bookies         |-> {},
     recovery_phase         |-> 0,
     recovery_fragments     |-> <<>>,
     recovery_ensemble      |-> {},
     curr_read_entry        |-> Nil,
     read_responses         |-> {},
     writeback_entry        |-> Nil,
     last_recoverable_entry |-> Nil]

\* extend the per-entry map of acknowledgers with a new entry
AddKey(f, k, v) == [x \in (DOMAIN f) \union {k} |-> IF x = k THEN v ELSE f[x]]

(***************************************************************************)
(* An entry is acknowledged to the application once AckQuorum bookies have *)
(* confirmed it, but the last-add-confirmed only advances over the         *)
(* contiguous prefix of confirmed entries.  Acknowledged operations are    *)
(* removed from the pending operations of the client.                      *)
(***************************************************************************)
AckAddedEntries(c) ==                                                  \* O21
    LET acked   == { id \in DOMAIN c.confirmed :
                        Cardinality(c.confirmed[id]) >= AckQuorum }
        new_lac == CHOOSE i \in c.lac..c.lap :
                        /\ \A j \in (c.lac + 1)..i : j \in acked
                        /\ (i + 1) \notin acked
    IN [c EXCEPT !.lac             = new_lac,
                 !.pending_add_ops = { op \in c.pending_add_ops :
                                            op.entry.id > new_lac },
                 !.confirmed       = [id \in { k \in DOMAIN c.confirmed :
                                                    k > new_lac } |->
                                            c.confirmed[id]]]

\* a pending add op must be resent when its ensemble is no longer the
\* ensemble of the current fragment of the client
NeedsResend(op, curr_fragment) ==                                      \* O23
    op.ensemble # curr_fragment.ensemble

(***************************************************************************)
(* The status of a recovery read, given the responses received so far.     *)
(*   OK                a bookie has the entry, it must be written back     *)
(*   NoSuchEntry       enough bookies do not have the entry for it to be   *)
(*                     unrecoverable - it is the first unrecoverable entry *)
(*   Unknown           every bookie has responded but the responses are    *)
(*                     inconclusive                                        *)
(*   NeedMoreResponses inconclusive so far, wait for more responses        *)
(***************************************************************************)
ReadStatus(c, responses) ==                                            \* O33
    IF \E m \in responses : m.code = OK
    THEN OK
    ELSE IF Cardinality({m \in responses : m.code = NoSuchEntry}) >= ReadableCopies
         THEN NoSuchEntry
         ELSE IF Cardinality(responses) >= Cardinality(c.recovery_ensemble)
              THEN Unknown
              ELSE NeedMoreResponses

(***************************************************************************)
(* Init                                                                    *)
(***************************************************************************)
Init ==
    /\ meta_status     = Nil
    /\ meta_fragments  = <<>>
    /\ meta_last_entry = 0
    /\ meta_version    = 0
    /\ b_entries       = [b \in Bookies |-> {}]
    /\ b_fenced        = [b \in Bookies |-> FALSE]
    /\ b_lac           = [b \in Bookies |-> 0]
    /\ clients         = [c \in Clients |-> InitClient(c)]
    /\ messages        = NoMessages

(***************************************************************************)
(* ACTION: ClientCreatesLedger                                             *)
(*                                                                         *)
(* A client creates the ledger with a valid write ensemble.  The ledger is *)
(* open and consists of a single fragment that starts at entry 1.          *)
(***************************************************************************)
ClientCreatesLedger(cid) ==
    /\ meta_status = Nil
    /\ clients[cid].status = Nil
    /\ \E ensemble \in Ensembles :
        LET fragment == [id |-> 1, ensemble |-> ensemble, first_entry_id |-> 1]
        IN /\ meta_status'    = STATUS_OPEN
           /\ meta_fragments' = <<fragment>>
           /\ meta_version'   = meta_version + 1
           /\ clients'        = [clients EXCEPT ![cid] =
                                    [@ EXCEPT !.status         = STATUS_OPEN,
                                              !.meta_version   = meta_version + 1,
                                              !.meta_fragments = <<fragment>>,
                                              !.curr_fragment  = fragment]]
    /\ UNCHANGED <<meta_last_entry, b_entries, b_fenced, b_lac, messages>>

(***************************************************************************)
(* ACTION: ClientSendsAddEntryRequests                                     *)
(*                                                                         *)
(* The original writer pipelines the next entry to every bookie of its     *)
(* current fragment ensemble.  The number of entries is bounded by         *)
(* SendLimit and the number of outstanding operations by InflightLimit.    *)
(***************************************************************************)
ClientSendsAddEntryRequests(cid) ==
    LET c == clients[cid]
    IN /\ c.status = STATUS_OPEN
       /\ c.curr_fragment # Nil
       /\ c.lap < SendLimit
       /\ Cardinality(c.pending_add_ops) < InflightLimit
       /\ LET entry == [id |-> c.lap + 1, data |-> c.lap + 1]
              op    == [entry       |-> entry,
                        fragment_id |-> c.curr_fragment.id,
                        ensemble    |-> c.curr_fragment.ensemble]
          IN /\ clients' = [clients EXCEPT ![cid] =
                                [c EXCEPT !.lap             = entry.id,
                                          !.pending_add_ops = @ \union {op},
                                          !.confirmed       = AddKey(@, entry.id, {})]]
             /\ SendMessages(AddEntryRequests(c, entry,
                                              c.curr_fragment.ensemble, FALSE))
       /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                      b_entries, b_fenced, b_lac>>

(***************************************************************************)
(* ACTION: BookieSendsAddConfirmedResponse                                 *)
(*                                                                         *)
(* A bookie stores an entry and confirms it.  A regular add is only        *)
(* accepted while the ledger is not fenced on that bookie, a recovery add  *)
(* is always accepted.  The bookie also learns the last-add-confirmed that *)
(* the client piggybacked on the request.                                  *)
(***************************************************************************)
BookieSendsAddConfirmedResponse ==
    \E msg \in DOMAIN messages :
        /\ ReceivableMessageOfType(msg, AddEntryRequestMessage)
        /\ \/ b_fenced[msg.bookie] = FALSE
           \/ msg.recovery = TRUE
        /\ b_entries' = [b_entries EXCEPT ![msg.bookie] = @ \union {msg.entry}]
        /\ b_lac'     = [b_lac EXCEPT ![msg.bookie] = Max(@, msg.lac)]
        /\ MessageProcessed(msg, {AddEntryResponse(msg, TRUE)})
        /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                       b_fenced, clients>>

(***************************************************************************)
(* ACTION: BookieSendsAddFencedResponse                                    *)
(*                                                                         *)
(* A bookie rejects a regular add because the ledger has been fenced.      *)
(***************************************************************************)
BookieSendsAddFencedResponse ==
    \E msg \in DOMAIN messages :
        /\ ReceivableMessageOfType(msg, AddEntryRequestMessage)
        /\ b_fenced[msg.bookie] = TRUE
        /\ msg.recovery = FALSE
        /\ MessageProcessed(msg, {AddEntryResponse(msg, FALSE)})
        /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                       b_entries, b_fenced, b_lac, clients>>

(***************************************************************************)
(* ACTION: ClientReceivesAddConfirmedResponse                              *)
(*                                                                         *)
(* A client (the writer or a recovery client writing an entry back)        *)
(* registers a positive add response.  Only bookies of the current         *)
(* fragment ensemble count, so that an entry is only acknowledged once     *)
(* AckQuorum bookies of the fragment that holds it have stored it.         *)
(***************************************************************************)
ClientReceivesAddConfirmedResponse(cid) ==
    LET c == clients[cid]
    IN /\ c.status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
       /\ c.curr_fragment # Nil
       /\ \E msg \in DOMAIN messages :
            /\ ReceivableMessageOfType(msg, AddEntryResponseMessage)
            /\ msg.cid = cid
            /\ msg.success = TRUE
            /\ msg.entry.id \in DOMAIN c.confirmed
            /\ msg.bookie \in c.curr_fragment.ensemble
            /\ LET c1 == [c EXCEPT !.confirmed =
                                [@ EXCEPT ![msg.entry.id] = @ \union {msg.bookie}]]
               IN clients' = [clients EXCEPT ![cid] = AckAddedEntries(c1)]
            /\ ProcessedMessage(msg)
       /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                      b_entries, b_fenced, b_lac>>

(***************************************************************************)
(* ACTION: ClientReceivesAddFencedResponse                                 *)
(*                                                                         *)
(* The original writer learns that a bookie has been fenced.  The bookie   *)
(* is treated as failed which will trigger an ensemble change.  That       *)
(* ensemble change requires a metadata update and it is that update which  *)
(* will tell the writer that it has been superseded by a recovery client.  *)
(***************************************************************************)
ClientReceivesAddFencedResponse(cid) ==
    LET c == clients[cid]
    IN /\ c.status = STATUS_OPEN
       /\ c.curr_fragment # Nil
       /\ \E msg \in DOMAIN messages :
            /\ ReceivableMessageOfType(msg, AddEntryResponseMessage)
            /\ msg.cid = cid
            /\ msg.success = FALSE
            /\ msg.bookie \in c.curr_fragment.ensemble
            /\ clients' = [clients EXCEPT ![cid] =
                                [c EXCEPT !.failed_bookies = @ \union {msg.bookie}]]
            /\ ProcessedMessage(msg)
       /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                      b_entries, b_fenced, b_lac>>

(***************************************************************************)
(* ACTION: ClientChangesEnsemble                                           *)
(*                                                                         *)
(* One or more bookies of the current ensemble are unavailable (either     *)
(* because they returned a fenced response or because they do not respond  *)
(* at all).  The client replaces them by performing a compare-and-swap on  *)
(* the metadata.  The new fragment starts at the first unacknowledged      *)
(* entry of the client, so any fragment that would only hold entries from  *)
(* that entry on is replaced.                                              *)
(*                                                                         *)
(* When the compare-and-swap fails, or when no ensemble is available, the  *)
(* client cannot continue: a writer withdraws and a recovery client        *)
(* aborts.                                                                 *)
(***************************************************************************)
ChangeEnsemble(cid, new_ensemble, failed) ==
    LET c        == clients[cid]
        first_id == c.lac + 1
        keep     == SelectSeq(c.meta_fragments,
                              LAMBDA f : f.first_entry_id < first_id)
        new_frag == [id             |-> Len(keep) + 1,
                     ensemble       |-> new_ensemble,
                     first_entry_id |-> first_id]
        new_frags == Append(keep, new_frag)
    IN /\ meta_fragments' = new_frags
       /\ meta_version'   = meta_version + 1
       /\ clients' = [clients EXCEPT ![cid] =
                        [c EXCEPT !.meta_version   = meta_version + 1,
                                  !.meta_fragments = new_frags,
                                  !.curr_fragment  = new_frag,
                                  !.failed_bookies = failed,
                                  !.confirmed      =
                                        [id \in DOMAIN c.confirmed |->
                                            IF id >= first_id
                                            THEN c.confirmed[id] \intersect new_ensemble
                                            ELSE c.confirmed[id]]]]
       /\ UNCHANGED <<meta_status, meta_last_entry, b_entries, b_fenced, b_lac,
                      messages>>

AbandonLedger(cid) ==
    /\ clients' = [clients EXCEPT ![cid].status =
                        IF clients[cid].status = STATUS_IN_RECOVERY
                        THEN RECOVERY_ABORTED
                        ELSE CLIENT_WITHDRAWN]
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                   b_entries, b_fenced, b_lac, messages>>

ClientChangesEnsemble(cid) ==
    LET c == clients[cid]
    IN /\ c.status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
       /\ c.curr_fragment # Nil
       \* a recovery client only writes, and so only replaces bookies, once
       \* it has fenced the ledger and started to read entries back
       /\ c.status = STATUS_IN_RECOVERY => c.recovery_phase = ReadWritePhase
       \* an ensemble change is triggered by an add op that cannot complete:
       \* either a bookie rejected it because the ledger is fenced there, or
       \* the bookie is unavailable and never answers
       /\ \E op \in c.pending_add_ops :
          \E failed_bookie \in c.curr_fragment.ensemble \ c.confirmed[op.entry.id] :
            \* the writer gives up on a bookie that rejected the add because
            \* the ledger is fenced there, a recovery client gives up on a
            \* bookie of its write back that does not answer
            /\ \/ failed_bookie \in c.failed_bookies
               \/ c.status = STATUS_IN_RECOVERY
            /\ LET all_failed == c.failed_bookies \union {failed_bookie}
                   keep       == c.curr_fragment.ensemble \ all_failed
               IN IF /\ c.meta_version = meta_version
                     /\ meta_status # STATUS_CLOSED
                     /\ EnsembleAvailable(keep, all_failed)
                  THEN \E new_ensemble \in Ensembles :
                            /\ IsValidEnsemble(new_ensemble, keep, all_failed)
                            /\ ChangeEnsemble(cid, new_ensemble, all_failed)
                  ELSE AbandonLedger(cid)

(***************************************************************************)
(* ACTION: ClientResendsPendingAddOp                                       *)
(*                                                                         *)
(* After an ensemble change the pending add ops that were sent to the old  *)
(* ensemble are resent, in order, to the bookies of the new ensemble that  *)
(* have not confirmed them yet.                                            *)
(***************************************************************************)
ClientResendsPendingAddOp(cid) ==
    LET c == clients[cid]
    IN /\ c.status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
       /\ c.curr_fragment # Nil
       /\ \E op \in c.pending_add_ops :
            /\ NeedsResend(op, c.curr_fragment)
            /\ \A op2 \in c.pending_add_ops :
                    op2.entry.id < op.entry.id => ~NeedsResend(op2, c.curr_fragment)
            /\ LET new_op == [op EXCEPT !.fragment_id = c.curr_fragment.id,
                                        !.ensemble    = c.curr_fragment.ensemble]
                   bookies == c.curr_fragment.ensemble \ c.confirmed[op.entry.id]
               IN /\ clients' = [clients EXCEPT ![cid] =
                                    [c EXCEPT !.pending_add_ops =
                                        (@ \ {op}) \union {new_op}]]
                  /\ SendMessages(AddEntryRequests(c, op.entry, bookies,
                                                   c.status = STATUS_IN_RECOVERY))
       /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                      b_entries, b_fenced, b_lac>>

(***************************************************************************)
(* ACTION: ClientClosesLedgerSuccess                                       *)
(*                                                                         *)
(* The original writer closes the ledger at its last-add-confirmed.  This  *)
(* is only possible while its view of the metadata is still current.       *)
(***************************************************************************)
ClientClosesLedgerSuccess(cid) ==
    LET c == clients[cid]
    IN /\ c.status = STATUS_OPEN
       /\ c.pending_add_ops = {}
       /\ c.meta_version = meta_version
       /\ meta_status = STATUS_OPEN
       /\ meta_status'     = STATUS_CLOSED
       /\ meta_last_entry' = c.lac
       /\ meta_version'    = meta_version + 1
       /\ clients' = [clients EXCEPT ![cid] =
                        [c EXCEPT !.status       = STATUS_CLOSED,
                                  !.meta_version = meta_version + 1]]
       /\ UNCHANGED <<meta_fragments, b_entries, b_fenced, b_lac, messages>>

(***************************************************************************)
(* ACTION: ClientClosesLedgerFail                                          *)
(*                                                                         *)
(* The original writer tries to close the ledger but its view of the       *)
(* metadata is stale: a recovery client has taken over the ledger.  The    *)
(* writer withdraws.                                                       *)
(***************************************************************************)
ClientClosesLedgerFail(cid) ==
    LET c == clients[cid]
    IN /\ c.status = STATUS_OPEN
       /\ \/ c.meta_version # meta_version
          \/ meta_status # STATUS_OPEN
       /\ clients' = [clients EXCEPT ![cid] = [c EXCEPT !.status = CLIENT_WITHDRAWN]]
       /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                      b_entries, b_fenced, b_lac, messages>>

(***************************************************************************)
(* ACTION: ClientStartsRecovery                                            *)
(*                                                                         *)
(* A client starts the recovery of an open ledger.  In one atomic step it  *)
(* marks the ledger as being in recovery (which serializes it against the  *)
(* metadata operations of the original writer) and sends a fencing LAC     *)
(* read to every bookie of the ensemble of the last fragment.              *)
(***************************************************************************)
ClientStartsRecovery(cid) ==
    LET c         == clients[cid]
        last_frag == Last(meta_fragments)
    IN /\ c.status = Nil
       /\ meta_status = STATUS_OPEN
       /\ meta_status'  = STATUS_IN_RECOVERY
       /\ meta_version' = meta_version + 1
       /\ clients' = [clients EXCEPT ![cid] =
                        [c EXCEPT !.status             = STATUS_IN_RECOVERY,
                                  !.meta_version       = meta_version + 1,
                                  !.meta_fragments     = meta_fragments,
                                  !.recovery_fragments = meta_fragments,
                                  !.curr_fragment      = last_frag,
                                  !.recovery_ensemble  = last_frag.ensemble,
                                  !.recovery_phase     = FencingPhase]]
       /\ SendMessages(FenceRequests(c, last_frag.ensemble))
       /\ UNCHANGED <<meta_fragments, meta_last_entry, b_entries, b_fenced, b_lac>>

(***************************************************************************)
(* ACTION: BookieSendsFencingReadLacResponse                               *)
(*                                                                         *)
(* A bookie fences the ledger and only then replies with its LAC.          *)
(***************************************************************************)
BookieSendsFencingReadLacResponse ==
    \E msg \in DOMAIN messages :
        /\ ReceivableMessageOfType(msg, FenceRequestMessage)
        /\ b_fenced' = [b_fenced EXCEPT ![msg.bookie] = TRUE]
        /\ MessageProcessed(msg, {FenceResponse(msg, b_lac[msg.bookie])})
        /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                       b_entries, b_lac, clients>>

(***************************************************************************)
(* ACTION: ClientReceivesFencingReadLacResponse                            *)
(*                                                                         *)
(* The recovery client gathers LAC responses.  Once it has enough of them  *)
(* to cover every possible ack quorum (WriteQuorum - AckQuorum + 1) it     *)
(* knows that no entry can be acknowledged by the original writer any      *)
(* more and it starts the read/write phase from the highest LAC it saw.    *)
(***************************************************************************)
ClientReceivesFencingReadLacResponse(cid) ==
    LET c == clients[cid]
    IN /\ c.status = STATUS_IN_RECOVERY
       /\ c.recovery_phase = FencingPhase
       /\ \E msg \in DOMAIN messages :
            /\ ReceivableMessageOfType(msg, FenceResponseMessage)
            /\ msg.cid = cid
            /\ msg.bookie \in c.recovery_ensemble
            /\ LET c1 == [c EXCEPT !.fenced = @ \union {msg.bookie},
                                   !.lac    = Max(@, msg.lac),
                                   !.lap    = Max(@, msg.lac)]
               IN clients' = [clients EXCEPT ![cid] =
                                IF Cardinality(c1.fenced) >= ReadableCopies
                                THEN [c1 EXCEPT !.recovery_phase = ReadWritePhase]
                                ELSE c1]
            /\ ProcessedMessage(msg)
       /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                      b_entries, b_fenced, b_lac>>

(***************************************************************************)
(* ACTION: ClientSendsRecoveryReadRequests                                 *)
(*                                                                         *)
(* The recovery client reads the entries after its LAC, one at a time,     *)
(* from the ensemble that held that entry when the recovery started.  The  *)
(* reads are fencing reads so that a negative response can never later     *)
(* become a positive one.                                                  *)
(***************************************************************************)
ClientSendsRecoveryReadRequests(cid) ==
    LET c == clients[cid]
    IN /\ c.status = STATUS_IN_RECOVERY
       /\ c.recovery_phase = ReadWritePhase
       /\ c.curr_read_entry = Nil
       /\ c.writeback_entry = Nil
       /\ c.last_recoverable_entry = Nil
       /\ Cardinality(c.pending_add_ops) < InflightLimit
       /\ LET read_id  == c.lap + 1
              ensemble == FragmentOf(read_id, c.recovery_fragments).ensemble
          IN /\ clients' = [clients EXCEPT ![cid] =
                                [c EXCEPT !.curr_read_entry   = read_id,
                                          !.read_responses    = {},
                                          !.recovery_ensemble = ensemble]]
             /\ SendMessages(ReadRequests(c, read_id, ensemble))
       /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                      b_entries, b_fenced, b_lac>>

(***************************************************************************)
(* ACTION: BookieSendsReadResponse                                         *)
(*                                                                         *)
(* A bookie fences the ledger and then answers a recovery read.  It either *)
(* has the entry, or it does not have it, or it is unable to answer.       *)
(***************************************************************************)
BookieSendsReadResponse ==
    \E msg \in DOMAIN messages :
        /\ ReceivableMessageOfType(msg, ReadRequestMessage)
        /\ b_fenced' = [b_fenced EXCEPT ![msg.bookie] = msg.fence \/ @]
        /\ \/ /\ \E entry \in b_entries[msg.bookie] : entry.id = msg.entry_id
              /\ LET entry == CHOOSE e \in b_entries[msg.bookie] :
                                    e.id = msg.entry_id
                 IN MessageProcessed(msg, {ReadResponse(msg, entry, OK)})
           \/ /\ ~\E entry \in b_entries[msg.bookie] : entry.id = msg.entry_id
              /\ MessageProcessed(msg, {ReadResponse(msg, Nil, NoSuchEntry)})
        /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                       b_entries, b_lac, clients>>

(***************************************************************************)
(* ACTION: ClientReceivesRecoveryReadResponse                              *)
(*                                                                         *)
(* A positive response tells the client which entry it must write back.    *)
(* Enough negative responses tell it that the entry it was reading is the  *)
(* first unrecoverable entry, so the ledger must be closed at the previous *)
(* entry.  Responses that are inconclusive so far simply accumulate; when  *)
(* every bookie has answered without a conclusion the recovery is aborted. *)
(***************************************************************************)
ClientReceivesRecoveryReadResponse(cid) ==
    LET c == clients[cid]
    IN /\ c.status = STATUS_IN_RECOVERY
       /\ c.recovery_phase = ReadWritePhase
       /\ c.curr_read_entry # Nil
       /\ \E msg \in DOMAIN messages :
            /\ ReceivableMessageOfType(msg, ReadResponseMessage)
            /\ msg.cid = cid
            /\ msg.entry_id = c.curr_read_entry
            /\ msg.bookie \in c.recovery_ensemble
            /\ LET responses == c.read_responses \union {msg}
                   status    == ReadStatus(c, responses)
               IN clients' = [clients EXCEPT ![cid] =
                    CASE status = OK ->
                            [c EXCEPT !.writeback_entry =
                                        (CHOOSE m \in responses : m.code = OK).entry,
                                      !.curr_read_entry = Nil,
                                      !.read_responses  = {}]
                      [] status = NoSuchEntry ->
                            [c EXCEPT !.last_recoverable_entry = c.curr_read_entry - 1,
                                      !.curr_read_entry        = Nil,
                                      !.read_responses         = {}]
                      [] status = Unknown ->
                            [c EXCEPT !.status           = RECOVERY_ABORTED,
                                      !.curr_read_entry  = Nil,
                                      !.read_responses   = {}]
                      [] OTHER ->
                            [c EXCEPT !.read_responses = responses]]
            /\ ProcessedMessage(msg)
       /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                      b_entries, b_fenced, b_lac>>

(***************************************************************************)
(* ACTION: ClientWritesBackEntry                                           *)
(*                                                                         *)
(* The recovery client writes an entry it read back to the ensemble of its *)
(* current fragment.  The write is a recovery add, so it is accepted even  *)
(* though the ledger is fenced.  It is acknowledged and it triggers an     *)
(* ensemble change on failure exactly like a regular add.                  *)
(***************************************************************************)
ClientWritesBackEntry(cid) ==
    LET c == clients[cid]
    IN /\ c.status = STATUS_IN_RECOVERY
       /\ c.recovery_phase = ReadWritePhase
       /\ c.writeback_entry # Nil
       /\ c.curr_fragment # Nil
       /\ LET entry == c.writeback_entry
              op    == [entry       |-> entry,
                        fragment_id |-> c.curr_fragment.id,
                        ensemble    |-> c.curr_fragment.ensemble]
          IN /\ clients' = [clients EXCEPT ![cid] =
                                [c EXCEPT !.lap             = entry.id,
                                          !.pending_add_ops = @ \union {op},
                                          !.confirmed       = AddKey(@, entry.id, {}),
                                          !.writeback_entry = Nil]]
             /\ SendMessages(AddEntryRequests(c, entry,
                                              c.curr_fragment.ensemble, TRUE))
       /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                      b_entries, b_fenced, b_lac>>

(***************************************************************************)
(* ACTION: RecoveryClientClosesLedger                                      *)
(*                                                                         *)
(* Once the recovery client has reached the first unrecoverable entry and  *)
(* every entry before it has been written back, it closes the ledger at    *)
(* the last recoverable entry.  A failed compare-and-swap aborts the       *)
(* recovery.                                                               *)
(***************************************************************************)
RecoveryClientClosesLedger(cid) ==
    LET c == clients[cid]
    IN /\ c.status = STATUS_IN_RECOVERY
       /\ c.recovery_phase = ReadWritePhase
       /\ c.last_recoverable_entry # Nil
       /\ c.pending_add_ops = {}
       /\ c.writeback_entry = Nil
       /\ c.curr_read_entry = Nil
       /\ IF /\ c.meta_version = meta_version
             /\ meta_status = STATUS_IN_RECOVERY
          THEN /\ meta_status'     = STATUS_CLOSED
               /\ meta_last_entry' = c.lac
               /\ meta_version'    = meta_version + 1
               /\ clients' = [clients EXCEPT ![cid] =
                                [c EXCEPT !.status       = STATUS_CLOSED,
                                          !.meta_version = meta_version + 1]]
               /\ UNCHANGED <<meta_fragments, b_entries, b_fenced, b_lac, messages>>
          ELSE /\ clients' = [clients EXCEPT ![cid] =
                                [c EXCEPT !.status = RECOVERY_ABORTED]]
               /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                              meta_version, b_entries, b_fenced, b_lac, messages>>

(***************************************************************************)
(* Next                                                                    *)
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
(* TypeOK                                                                  *)
(***************************************************************************)
ClientStatuses == {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED,
                   CLIENT_WITHDRAWN, RECOVERY_ABORTED}

PendingAddOpType == [entry       : Entries,
                     fragment_id : Nat,
                     ensemble    : Ensembles]

ClientTypeOK(c) ==
    /\ c.id \in Clients
    /\ c.meta_version \in {Nil} \union Nat
    /\ \A i \in DOMAIN c.meta_fragments : c.meta_fragments[i] \in FragmentType
    /\ c.status \in ClientStatuses
    /\ c.curr_fragment \in {Nil} \union FragmentType
    /\ c.pending_add_ops \subseteq PendingAddOpType
    /\ c.lap \in 0..(SendLimit + 1)
    /\ c.lac \in 0..(SendLimit + 1)
    /\ c.lac <= c.lap
    /\ DOMAIN c.confirmed \subseteq EntryIds
    /\ \A id \in DOMAIN c.confirmed : c.confirmed[id] \subseteq Bookies
    /\ c.fenced \subseteq Bookies
    /\ c.failed_bookies \subseteq Bookies
    /\ c.recovery_phase \in {0, FencingPhase, ReadWritePhase}
    /\ \A i \in DOMAIN c.recovery_fragments :
            c.recovery_fragments[i] \in FragmentType
    /\ c.recovery_ensemble \subseteq Bookies
    /\ c.curr_read_entry \in {Nil} \union 1..(SendLimit + 1)
    /\ \A m \in c.read_responses :
            /\ m.type = ReadResponseMessage
            /\ m.cid = c.id
            /\ m.code \in {OK, NoSuchEntry, Unknown}
            /\ m.entry \in {Nil} \union Entries
    /\ c.writeback_entry \in {Nil} \union Entries
    /\ c.last_recoverable_entry \in {Nil} \union 0..(SendLimit + 1)

MessageTypeOK(m) ==
    /\ m.type \in {AddEntryRequestMessage, AddEntryResponseMessage,
                   FenceRequestMessage, FenceResponseMessage,
                   ReadRequestMessage, ReadResponseMessage}
    /\ m.bookie \in Bookies
    /\ m.cid \in Clients

TypeOK ==
    /\ meta_status \in {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED}
    /\ \A i \in DOMAIN meta_fragments : meta_fragments[i] \in FragmentType
    /\ meta_last_entry \in 0..SendLimit
    /\ meta_version \in Nat
    /\ \A b \in Bookies : b_entries[b] \subseteq Entries
    /\ b_fenced \in [Bookies -> BOOLEAN]
    /\ b_lac \in [Bookies -> 0..SendLimit]
    /\ \A cid \in Clients : ClientTypeOK(clients[cid])
    /\ \A m \in DOMAIN messages : MessageTypeOK(m) /\ messages[m] \in Nat \ {0}

(***************************************************************************)
(* INVARIANT: NoDivergenceBetweenClientAndMetaData                         *)
(*                                                                         *)
(* A client can only obtain a view of the metadata by writing it, so as    *)
(* long as its version matches the version of the metadata store, its view *)
(* must be identical to the metadata.                                      *)
(***************************************************************************)
NoDivergenceBetweenClientAndMetaData ==
    \A cid \in Clients :
        (/\ clients[cid].status # Nil
         /\ clients[cid].meta_version = meta_version)
            => clients[cid].meta_fragments = meta_fragments

(***************************************************************************)
(* INVARIANT: AllAckedEntriesAreReadable                                   *)
(*                                                                         *)
(* Every entry that was acknowledged to an application must remain         *)
(* readable.  An entry is readable when at least (WriteQuorum - AckQuorum  *)
(* + 1) bookies of the ensemble of the fragment that holds it have stored  *)
(* it, because then every subset of the ensemble that is large enough to   *)
(* have acknowledged the entry holds a copy of it.  In addition, once the  *)
(* ledger is closed, no acknowledged entry may have been truncated.        *)
(*                                                                         *)
(* Entries above the last-add-confirmed of a recovery client are being     *)
(* re-replicated by that client: the metadata already maps them to the new *)
(* ensemble while the write back is still in flight, so they are exempt    *)
(* from the copy count until the recovery has closed the ledger (at which  *)
(* point the truncation clause applies to them).                           *)
(***************************************************************************)
BookiesWithEntry(entry_id) ==
    { b \in Bookies : \E e \in b_entries[b] : e.id = entry_id }

EntryIsReadable(entry_id) ==
    /\ Len(meta_fragments) > 0
    /\ LET ensemble == FragmentOf(entry_id, meta_fragments).ensemble
       IN Cardinality(ensemble \intersect BookiesWithEntry(entry_id))
            >= ReadableCopies

EntryIsBeingRecovered(entry_id) ==
    \E cid \in Clients :
        /\ clients[cid].status \in {STATUS_IN_RECOVERY, RECOVERY_ABORTED}
        /\ clients[cid].recovery_phase = ReadWritePhase
        /\ entry_id > clients[cid].lac

AllAckedEntriesAreReadable ==
    \A cid \in Clients :
        clients[cid].status # Nil =>
            \A entry_id \in 1..clients[cid].lac :
                /\ meta_status = STATUS_CLOSED => entry_id <= meta_last_entry
                /\ \/ EntryIsReadable(entry_id)
                   \/ EntryIsBeingRecovered(entry_id)

(***************************************************************************)
(* LIVENESS                                                                *)
(*                                                                         *)
(* Eventually no client is still open or in recovery.  Note that Spec      *)
(* itself has no fairness, so this property only holds of a specification  *)
(* that adds fairness constraints.                                         *)
(***************************************************************************)
NoClientIsActive ==
    \A cid \in Clients :
        clients[cid].status \notin {STATUS_OPEN, STATUS_IN_RECOVERY}

Liveness == <>[]NoClientIsActive

(***************************************************************************)
(* Bookies and clients are interchangeable, which lets TLC explore the      *)
(* state space up to permutations of them.                                  *)
(***************************************************************************)
Symmetry == Permutations(Bookies) \union Permutations(Clients)

=============================================================================
