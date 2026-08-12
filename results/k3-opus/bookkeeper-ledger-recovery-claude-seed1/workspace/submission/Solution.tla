-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* A model of the Apache BookKeeper protocol for a single ledger.          *)
(*                                                                         *)
(* One ledger is replicated over a set of Bookies and is written by one    *)
(* client at a time. Any other client may try to recover the ledger, which  *)
(* fences the last fragment, discovers the last recoverable entry and       *)
(* closes the ledger.                                                       *)
(*                                                                         *)
(* The model includes:                                                      *)
(*  - the original writer, with pipelined adds bounded by SendLimit and     *)
(*    InflightLimit                                                         *)
(*  - ensemble changes (with metadata versioning acting as a serializer)    *)
(*  - ledger recovery (fencing, recovery reads, write backs, close)         *)
(*  - asynchronous messaging with arbitrary delays and orderings            *)
(***************************************************************************)
EXTENDS Integers, Sequences, FiniteSets, TLC

CONSTANTS Bookies,                    \* the set of bookies
          Clients,                    \* the set of clients
          WriteQuorum,                \* the size of an ensemble/write quorum
          AckQuorum,                  \* the number of acks needed to confirm
          SendLimit,                  \* the highest entry id the writer creates
          InflightLimit               \* the max number of outstanding adds

CONSTANTS Nil,                        \* the null value
          NoSuchEntry,                \* a negative read response code
          Unknown,                    \* an inconclusive read status
          OK,                         \* a positive read response code
          NeedMoreResponses           \* a read status: not yet decidable

CONSTANTS STATUS_OPEN,
          STATUS_IN_RECOVERY,
          STATUS_CLOSED,
          CLIENT_WITHDRAWN,           \* a client that lost a metadata race
          RECOVERY_ABORTED            \* a recovery client that lost a race

CONSTANTS AddEntryRequestMessage,
          AddEntryResponseMessage,
          FenceRequestMessage,
          FenceResponseMessage,
          ReadRequestMessage,
          ReadResponseMessage

ASSUME /\ WriteQuorum \in Nat /\ WriteQuorum > 0
       /\ AckQuorum \in Nat /\ AckQuorum > 0
       /\ AckQuorum <= WriteQuorum
       /\ WriteQuorum <= Cardinality(Bookies)
       /\ SendLimit \in Nat
       /\ InflightLimit \in Nat /\ InflightLimit > 0

VARIABLES meta_status,                \* the ledger status in the metadata store
          meta_fragments,             \* the ordered fragments of the ledger
          meta_last_entry,            \* the final entry id (once closed)
          meta_version,               \* the metadata version
          b_entries,                  \* the entries stored by each bookie
          b_fenced,                   \* whether the ledger is fenced on a bookie
          b_lac,                      \* the last add confirmed of each bookie
          clients,                    \* the state of each client
          messages                    \* the in-flight messages (a bag)

meta_vars   == <<meta_status, meta_fragments, meta_last_entry, meta_version>>
bookie_vars == <<b_entries, b_fenced, b_lac>>
vars        == <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac, clients, messages>>

(***************************************************************************)
(* Types                                                                   *)
(***************************************************************************)

Statuses == {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED,
             CLIENT_WITHDRAWN, RECOVERY_ABORTED}

EntryType    == [id: Nat, data: Nat]
FragmentType == [id: Nat, first_entry_id: Nat, ensemble: SUBSET Bookies]
PendingOpType == [entry: EntryType, fragment_id: Nat, ensemble: SUBSET Bookies]

AddEntryRequestType ==
    [type: {AddEntryRequestMessage}, bookie: Bookies, cid: Clients,
     entry: EntryType, lac: Nat, recovery: BOOLEAN]

AddEntryResponseType ==
    [type: {AddEntryResponseMessage}, bookie: Bookies, cid: Clients,
     entry: EntryType, recovery: BOOLEAN, success: BOOLEAN]

FenceRequestType ==
    [type: {FenceRequestMessage}, bookie: Bookies, cid: Clients]

FenceResponseType ==
    [type: {FenceResponseMessage}, bookie: Bookies, cid: Clients, lac: Nat]

ReadRequestType ==
    [type: {ReadRequestMessage}, bookie: Bookies, cid: Clients, entry_id: Nat]

ReadResponseType ==
    [type: {ReadResponseMessage}, bookie: Bookies, cid: Clients,
     entry_id: Nat, entry: EntryType \union {Nil}, code: {OK, NoSuchEntry, Unknown}]

IsMessage(m) ==
    \/ m \in AddEntryRequestType
    \/ m \in AddEntryResponseType
    \/ m \in FenceRequestType
    \/ m \in FenceResponseType
    \/ m \in ReadRequestType
    \/ m \in ReadResponseType

IsClientState(c) ==
    /\ c.id \in Clients
    /\ c.status \in Statuses
    /\ c.meta_version \in Nat \union {Nil}
    /\ \A i \in DOMAIN c.meta_fragments : c.meta_fragments[i] \in FragmentType
    /\ c.curr_fragment \in FragmentType \union {Nil}
    /\ \A op \in c.pending_add_ops : op \in PendingOpType
    /\ c.lap \in Nat
    /\ c.lac \in Nat
    /\ c.lac <= c.lap
    /\ \A id \in DOMAIN c.confirmed : id \in Nat /\ c.confirmed[id] \subseteq Bookies
    /\ c.fenced \subseteq Bookies
    /\ c.recovery_ensemble \subseteq Bookies
    /\ c.curr_read_entry \in Nat \union {Nil}
    /\ \A r \in c.read_responses : r \in ReadResponseType
    /\ c.last_recoverable_entry \in Nat \union {Nil}

TypeOK ==
    /\ meta_status \in {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED}
    /\ \A i \in DOMAIN meta_fragments : meta_fragments[i] \in FragmentType
    /\ meta_last_entry \in Nat
    /\ meta_version \in Nat
    /\ DOMAIN b_entries = Bookies
    /\ \A b \in Bookies : \A e \in b_entries[b] : e \in EntryType
    /\ DOMAIN b_fenced = Bookies
    /\ \A b \in Bookies : b_fenced[b] \in BOOLEAN
    /\ DOMAIN b_lac = Bookies
    /\ \A b \in Bookies : b_lac[b] \in Nat
    /\ DOMAIN clients = Clients
    /\ \A cid \in Clients : IsClientState(clients[cid])
    /\ \A m \in DOMAIN messages : IsMessage(m) /\ messages[m] \in Nat

(***************************************************************************)
(* Helpers                                                                 *)
(***************************************************************************)

Min(a, b) == IF a < b THEN a ELSE b
Max(a, b) == IF a > b THEN a ELSE b

LastElement(s)  == s[Len(s)]
AllButLast(s)   == SubSeq(s, 1, Len(s) - 1)

\* The set s covers every possible ack quorum of a cohort of cohort_size
\* replicas, i.e. it intersects every subset of the cohort of size AckQuorum.
HasQuorumCoverage(s, cohort_size) ==
    Cardinality(s) >= ((cohort_size - AckQuorum) + 1)

\* The fragment with the given id
FragmentOf(fragment_id, fragments) ==
    LastElement(SelectSeq(fragments, LAMBDA f : f.id = fragment_id))

\* The index of the fragment that hosts the given entry id
FragmentIndexOfEntryId(entry_id, fragments) ==
    CHOOSE i \in DOMAIN fragments :
        /\ fragments[i].first_entry_id <= entry_id
        /\ \/ i = Len(fragments)
           \/ fragments[i + 1].first_entry_id > entry_id

\* The fragment (and hence the ensemble) that hosts the given entry id
FragmentOfEntryId(entry_id, fragments) ==
    fragments[FragmentIndexOfEntryId(entry_id, fragments)]

BookieHasEntry(b, entry_id) == \E e \in b_entries[b] : e.id = entry_id

\* The bookies of an ensemble that store the given entry
BookiesWithEntry(ensemble, entry_id) ==
    {b \in ensemble : BookieHasEntry(b, entry_id)}

\* A valid replacement ensemble. It must be of the right size, it must contain
\* the bookies that must be kept, must avoid the bookies that are deemed
\* unavailable and must differ from every ensemble used so far (a new ensemble
\* is only formed in order to replace a bookie that cannot be written to).
ValidEnsemble(ensemble, include_bookies, exclude_bookies) ==
    /\ Cardinality(ensemble) = WriteQuorum
    /\ ensemble \intersect exclude_bookies = {}
    /\ include_bookies \intersect ensemble = include_bookies
    /\ \A i \in DOMAIN meta_fragments : ensemble # meta_fragments[i].ensemble

EnsembleAvailable(include_bookies, exclude_bookies) ==
    \E ensemble \in SUBSET Bookies :
        ValidEnsemble(ensemble, include_bookies, exclude_bookies)

SelectEnsemble(include_bookies, exclude_bookies) ==
    CHOOSE ensemble \in SUBSET Bookies :
        ValidEnsemble(ensemble, include_bookies, exclude_bookies)

(***************************************************************************)
(* Messaging. messages is a bag: a function from message to the number of   *)
(* copies of that message that are in-flight.                              *)
(***************************************************************************)

EmptyBag == [m \in {} |-> 0]

MessagePending(msg) == /\ msg \in DOMAIN messages
                       /\ messages[msg] > 0

ReceivableMsgOfType(msg, msg_type) == /\ MessagePending(msg)
                                      /\ msg.type = msg_type

BagRemove(bag, msg) ==
    IF bag[msg] <= 1
    THEN [m \in (DOMAIN bag) \ {msg} |-> bag[m]]
    ELSE [bag EXCEPT ![msg] = @ - 1]

BagAddAll(bag, new_msgs) ==
    [m \in (DOMAIN bag) \union new_msgs |->
        IF m \in new_msgs
        THEN (IF m \in DOMAIN bag THEN bag[m] + 1 ELSE 1)
        ELSE bag[m]]

SendMessages(new_msgs) == messages' = BagAddAll(messages, new_msgs)

MessageProcessed(msg) == messages' = BagRemove(messages, msg)

ProcessedAndSend(msg, new_msgs) ==
    messages' = BagAddAll(BagRemove(messages, msg), new_msgs)

AddEntryRequestMessages(c, entry, ensemble, recovery) ==
    {[type     |-> AddEntryRequestMessage,
      bookie   |-> b,
      cid      |-> c.id,
      entry    |-> entry,
      lac      |-> c.lac,
      recovery |-> recovery] : b \in ensemble}

AddEntryResponse(add_entry_msg, success) ==
    [type     |-> AddEntryResponseMessage,
     bookie   |-> add_entry_msg.bookie,
     cid      |-> add_entry_msg.cid,
     entry    |-> add_entry_msg.entry,
     recovery |-> add_entry_msg.recovery,
     success  |-> success]

FenceRequestMessages(c, ensemble) ==
    {[type   |-> FenceRequestMessage,
      bookie |-> b,
      cid    |-> c.id] : b \in ensemble}

FenceResponse(fence_msg, lac) ==
    [type   |-> FenceResponseMessage,
     bookie |-> fence_msg.bookie,
     cid    |-> fence_msg.cid,
     lac    |-> lac]

ReadRequestMessages(c, entry_id, ensemble) ==
    {[type     |-> ReadRequestMessage,
      bookie   |-> b,
      cid      |-> c.id,
      entry_id |-> entry_id] : b \in ensemble}

ReadResponse(read_msg, entry, code) ==
    [type     |-> ReadResponseMessage,
     bookie   |-> read_msg.bookie,
     cid      |-> read_msg.cid,
     entry_id |-> read_msg.entry_id,
     entry    |-> entry,
     code     |-> code]

(***************************************************************************)
(* Client helpers                                                          *)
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
     recovery_ensemble      |-> {},
     curr_read_entry        |-> Nil,
     read_responses         |-> {},
     last_recoverable_entry |-> Nil]

\* An entry is acknowledged to the application once it has AckQuorum
\* confirmations. The last add confirmed only advances over a contiguous
\* prefix of confirmed entries.
EntryIsConfirmed(confirmed, entry_id) ==
    Cardinality(confirmed[entry_id]) >= AckQuorum

MaxContiguousConfirmedEntry(c, confirmed) ==
    IF \E id \in (c.lac + 1)..c.lap : ~EntryIsConfirmed(confirmed, id)
    THEN (CHOOSE id \in (c.lac + 1)..c.lap :
             /\ ~EntryIsConfirmed(confirmed, id)
             /\ \A id2 \in (c.lac + 1)..(id - 1) : EntryIsConfirmed(confirmed, id2)) - 1
    ELSE c.lap

\* The fragments after adding a new fragment that starts at first_entry_id.
\* When the last fragment would be left empty it is simply replaced.
UpdatedFragments(c, first_entry_id, new_ensemble) ==
    IF LastElement(c.meta_fragments).first_entry_id = first_entry_id
    THEN Append(AllButLast(c.meta_fragments),
                [id             |-> LastElement(c.meta_fragments).id,
                 first_entry_id |-> first_entry_id,
                 ensemble       |-> new_ensemble])
    ELSE Append(c.meta_fragments,
                [id             |-> Len(c.meta_fragments) + 1,
                 first_entry_id |-> first_entry_id,
                 ensemble       |-> new_ensemble])

\* The status of a set of recovery read responses for one entry.
ReadStatus(c, responses) ==
    IF \E r \in responses : r.code = OK
    THEN OK
    ELSE IF HasQuorumCoverage({r.bookie : r \in {r2 \in responses : r2.code = NoSuchEntry}},
                              Cardinality(c.recovery_ensemble))
         THEN NoSuchEntry
         ELSE IF Cardinality({r.bookie : r \in responses}) = Cardinality(c.recovery_ensemble)
              THEN Unknown
              ELSE NeedMoreResponses

(***************************************************************************)
(* Init                                                                    *)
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
    /\ messages       = EmptyBag

(***************************************************************************)
(* ACTION: ClientCreatesLedger                                             *)
(*                                                                         *)
(* A client creates the ledger with an open status and an initial          *)
(* ensemble of WriteQuorum bookies. This is the first fragment.            *)
(***************************************************************************)

ClientCreatesLedger(cid) ==
    /\ meta_status = Nil
    /\ clients[cid].status = Nil
    /\ EnsembleAvailable({}, {})
    /\ LET fragment == [id             |-> 1,
                        first_entry_id |-> 1,
                        ensemble       |-> SelectEnsemble({}, {})]
       IN /\ meta_status'    = STATUS_OPEN
          /\ meta_version'   = 1
          /\ meta_fragments' = <<fragment>>
          /\ clients' = [clients EXCEPT ![cid].status         = STATUS_OPEN,
                                        ![cid].meta_version   = 1,
                                        ![cid].meta_fragments = <<fragment>>,
                                        ![cid].curr_fragment  = fragment]
    /\ UNCHANGED <<meta_last_entry, bookie_vars, messages>>

(***************************************************************************)
(* ACTION: ClientSendsAddEntryRequests                                     *)
(*                                                                         *)
(* The original writer creates the next entry and sends it to every bookie *)
(* of its current ensemble. Entry creation is bounded by SendLimit and the *)
(* number of outstanding operations by InflightLimit.                      *)
(***************************************************************************)

ClientSendsAddEntryRequests(cid) ==
    /\ clients[cid].status = STATUS_OPEN
    /\ LET c        == clients[cid]
           entry_id == c.lap + 1
           entry    == [id |-> entry_id, data |-> entry_id]
           op       == [entry       |-> entry,
                        fragment_id |-> c.curr_fragment.id,
                        ensemble    |-> c.curr_fragment.ensemble]
       IN /\ entry_id <= SendLimit
          /\ Cardinality(c.pending_add_ops) < InflightLimit
          /\ clients' = [clients EXCEPT ![cid].lap             = entry_id,
                                        ![cid].pending_add_ops = @ \union {op},
                                        ![cid].confirmed       = @ @@ (entry_id :> {})]
          /\ SendMessages(AddEntryRequestMessages(c, entry, c.curr_fragment.ensemble, FALSE))
    /\ UNCHANGED <<meta_vars, bookie_vars>>

(***************************************************************************)
(* ACTION: BookieSendsAddConfirmedResponse                                 *)
(*                                                                         *)
(* A bookie stores an entry and confirms it. A normal add is only accepted *)
(* while the ledger is not fenced on that bookie. Recovery adds are        *)
(* accepted despite the fence as they are performed by the client that     *)
(* fenced the ledger.                                                      *)
(***************************************************************************)

BookieSendsAddConfirmedResponse ==
    \E msg \in DOMAIN messages :
        /\ ReceivableMsgOfType(msg, AddEntryRequestMessage)
        /\ \/ b_fenced[msg.bookie] = FALSE
           \/ msg.recovery = TRUE
        /\ b_entries' = [b_entries EXCEPT ![msg.bookie] = @ \union {msg.entry}]
        /\ b_lac'     = [b_lac EXCEPT ![msg.bookie] = Max(@, msg.lac)]
        /\ ProcessedAndSend(msg, {AddEntryResponse(msg, TRUE)})
        /\ UNCHANGED <<meta_vars, b_fenced, clients>>

(***************************************************************************)
(* ACTION: BookieSendsAddFencedResponse                                    *)
(*                                                                         *)
(* A bookie rejects a normal add because the ledger has been fenced.       *)
(***************************************************************************)

BookieSendsAddFencedResponse ==
    \E msg \in DOMAIN messages :
        /\ ReceivableMsgOfType(msg, AddEntryRequestMessage)
        /\ msg.recovery = FALSE
        /\ b_fenced[msg.bookie] = TRUE
        /\ ProcessedAndSend(msg, {AddEntryResponse(msg, FALSE)})
        /\ UNCHANGED <<meta_vars, bookie_vars, clients>>

(***************************************************************************)
(* ACTION: BookieSendsFencingReadLacResponse                               *)
(*                                                                         *)
(* A bookie fences the ledger and only then replies with its last add      *)
(* confirmed.                                                              *)
(***************************************************************************)

BookieSendsFencingReadLacResponse ==
    \E msg \in DOMAIN messages :
        /\ ReceivableMsgOfType(msg, FenceRequestMessage)
        /\ b_fenced' = [b_fenced EXCEPT ![msg.bookie] = TRUE]
        /\ ProcessedAndSend(msg, {FenceResponse(msg, b_lac[msg.bookie])})
        /\ UNCHANGED <<meta_vars, b_entries, b_lac, clients>>

(***************************************************************************)
(* ACTION: BookieSendsReadResponse                                         *)
(*                                                                         *)
(* A bookie answers a recovery read. Recovery reads are fencing reads, so   *)
(* that a negative response can never later become a positive one. The     *)
(* bookie may also fail to perform the read, which is an inconclusive      *)
(* answer.                                                                 *)
(***************************************************************************)

BookieSendsReadResponse ==
    \E msg \in DOMAIN messages :
        /\ ReceivableMsgOfType(msg, ReadRequestMessage)
        /\ b_fenced' = [b_fenced EXCEPT ![msg.bookie] = TRUE]
        /\ \/ /\ BookieHasEntry(msg.bookie, msg.entry_id)
              /\ ProcessedAndSend(msg,
                    {ReadResponse(msg,
                        CHOOSE e \in b_entries[msg.bookie] : e.id = msg.entry_id,
                        OK)})
           \/ /\ ~BookieHasEntry(msg.bookie, msg.entry_id)
              /\ ProcessedAndSend(msg, {ReadResponse(msg, Nil, NoSuchEntry)})
        /\ UNCHANGED <<meta_vars, b_entries, b_lac, clients>>

(***************************************************************************)
(* ACTION: ClientReceivesAddConfirmedResponse                              *)
(*                                                                         *)
(* A client receives a positive add response from a bookie of its current  *)
(* ensemble. Once an entry reaches AckQuorum confirmations, and every      *)
(* prior entry is confirmed too, the entries are acknowledged to the       *)
(* application: the last add confirmed advances over the contiguous        *)
(* confirmed prefix and those pending operations complete.                 *)
(***************************************************************************)

ClientReceivesAddConfirmedResponse(cid) ==
    /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ clients[cid].curr_fragment # Nil
    /\ \E msg \in DOMAIN messages :
        /\ ReceivableMsgOfType(msg, AddEntryResponseMessage)
        /\ msg.cid = cid
        /\ msg.success = TRUE
        /\ LET c         == clients[cid]
               \* a response of a bookie that is no longer part of the ensemble
               \* of the entry, or a response for an entry that is already
               \* acknowledged, is simply dropped
               counts    == /\ msg.bookie \in c.curr_fragment.ensemble
                            /\ msg.entry.id \in DOMAIN c.confirmed
                            /\ msg.entry.id > c.lac
               confirmed == IF counts
                            THEN [c.confirmed EXCEPT ![msg.entry.id] = @ \union {msg.bookie}]
                            ELSE c.confirmed
               new_lac   == MaxContiguousConfirmedEntry(c, confirmed)
           IN clients' = [clients EXCEPT
                              ![cid].confirmed       = confirmed,
                              ![cid].lac             = new_lac,
                              ![cid].pending_add_ops =
                                  {op \in c.pending_add_ops : op.entry.id > new_lac}]
        /\ MessageProcessed(msg)
    /\ UNCHANGED <<meta_vars, bookie_vars>>

(***************************************************************************)
(* ACTION: ClientReceivesAddFencedResponse                                 *)
(*                                                                         *)
(* The original writer learns that the ledger has been fenced by a         *)
(* recovery client. It cannot make progress with this ledger any more and  *)
(* so it withdraws.                                                        *)
(***************************************************************************)

ClientReceivesAddFencedResponse(cid) ==
    /\ clients[cid].status = STATUS_OPEN
    /\ \E msg \in DOMAIN messages :
        /\ ReceivableMsgOfType(msg, AddEntryResponseMessage)
        /\ msg.cid = cid
        /\ msg.success = FALSE
        /\ msg.recovery = FALSE
        /\ clients' = [clients EXCEPT ![cid].status = CLIENT_WITHDRAWN]
        /\ MessageProcessed(msg)
    /\ UNCHANGED <<meta_vars, bookie_vars>>

(***************************************************************************)
(* ACTION: ClientChangesEnsemble                                           *)
(*                                                                         *)
(* When a client cannot complete its pending adds because a bookie of the  *)
(* ensemble is unavailable, it replaces the ensemble by adding a new       *)
(* fragment that starts at the first unacknowledged entry. The metadata    *)
(* version serializes concurrent metadata changes: a client that lost the  *)
(* race withdraws (or aborts its recovery).                                *)
(***************************************************************************)

ClientChangesEnsembleSuccess(cid) ==
    LET c              == clients[cid]
        first_entry_id == c.lac + 1
    IN /\ meta_status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
       /\ c.meta_version = meta_version
       /\ c.curr_fragment.id = LastElement(c.meta_fragments).id
       /\ EnsembleAvailable({}, {})
       /\ LET new_ensemble  == SelectEnsemble({}, {})
              new_fragments == UpdatedFragments(c, first_entry_id, new_ensemble)
          IN /\ meta_fragments' = new_fragments
             /\ meta_version'   = meta_version + 1
             /\ clients' = [clients EXCEPT
                    ![cid].meta_fragments = new_fragments,
                    ![cid].meta_version   = meta_version + 1,
                    ![cid].curr_fragment  = LastElement(new_fragments),
                    \* confirmations of bookies that are no longer part of the
                    \* ensemble of a pending entry do not count any more
                    ![cid].confirmed      =
                        [id \in DOMAIN c.confirmed |->
                            IF id >= first_entry_id
                            THEN c.confirmed[id] \intersect new_ensemble
                            ELSE c.confirmed[id]]]
       /\ UNCHANGED <<meta_status, meta_last_entry, bookie_vars, messages>>

ClientChangesEnsembleFail(cid) ==
    /\ \/ clients[cid].meta_version # meta_version
       \/ meta_status = STATUS_CLOSED
    /\ clients' = [clients EXCEPT ![cid].status =
                        IF clients[cid].status = STATUS_OPEN
                        THEN CLIENT_WITHDRAWN
                        ELSE RECOVERY_ABORTED]
    /\ UNCHANGED <<meta_vars, bookie_vars, messages>>

\* The client has an outstanding add operation and there is no add response
\* left for it to process: the ensemble looks unavailable to it.
EnsembleUnavailable(cid) ==
    /\ clients[cid].pending_add_ops # {}
    /\ ~\E m \in DOMAIN messages :
            /\ MessagePending(m)
            /\ m.type = AddEntryResponseMessage
            /\ m.cid = cid

ClientChangesEnsemble(cid) ==
    /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ EnsembleUnavailable(cid)
    /\ \/ ClientChangesEnsembleSuccess(cid)
       \/ ClientChangesEnsembleFail(cid)

(***************************************************************************)
(* ACTION: ClientResendsPendingAddOp                                       *)
(*                                                                         *)
(* After an ensemble change, the pending adds that still target the old    *)
(* fragment are resent, in entry order, to the bookies of the new ensemble *)
(* that have not already confirmed the entry.                              *)
(***************************************************************************)

ClientResendsPendingAddOp(cid) ==
    /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ \E op \in clients[cid].pending_add_ops :
        \* the op was sent to an ensemble that is no longer the one of the
        \* fragment that hosts the entry
        /\ \/ op.fragment_id # clients[cid].curr_fragment.id
           \/ op.ensemble # clients[cid].curr_fragment.ensemble
        \* resend in entry order
        /\ \A op2 \in clients[cid].pending_add_ops :
                \/ /\ op2.fragment_id = clients[cid].curr_fragment.id
                   /\ op2.ensemble = clients[cid].curr_fragment.ensemble
                \/ op.entry.id <= op2.entry.id
        /\ LET c      == clients[cid]
               new_op == [entry       |-> op.entry,
                          fragment_id |-> c.curr_fragment.id,
                          ensemble    |-> c.curr_fragment.ensemble]
               dest   == c.curr_fragment.ensemble \ c.confirmed[op.entry.id]
           IN /\ clients' = [clients EXCEPT
                     ![cid].pending_add_ops = (@ \ {op}) \union {new_op}]
              /\ SendMessages(AddEntryRequestMessages(c, op.entry, dest,
                                    c.status = STATUS_IN_RECOVERY))
    /\ UNCHANGED <<meta_vars, bookie_vars>>

(***************************************************************************)
(* ACTION: ClientClosesLedgerSuccess                                       *)
(*                                                                         *)
(* The original writer closes the ledger at its last add confirmed. It can *)
(* only do so while its metadata view is current.                          *)
(***************************************************************************)

ClientClosesLedgerSuccess(cid) ==
    /\ clients[cid].status = STATUS_OPEN
    /\ clients[cid].meta_version = meta_version
    /\ meta_status = STATUS_OPEN
    /\ meta_status'     = STATUS_CLOSED
    /\ meta_last_entry' = clients[cid].lac
    /\ meta_version'    = meta_version + 1
    /\ clients' = [clients EXCEPT ![cid].status          = STATUS_CLOSED,
                                  ![cid].meta_version    = meta_version + 1,
                                  ![cid].pending_add_ops = {}]
    /\ UNCHANGED <<meta_fragments, bookie_vars, messages>>

(***************************************************************************)
(* ACTION: ClientClosesLedgerFail                                          *)
(*                                                                         *)
(* The original writer tries to close the ledger but its metadata view is  *)
(* stale: another client has changed the metadata. The client withdraws.   *)
(***************************************************************************)

ClientClosesLedgerFail(cid) ==
    /\ clients[cid].status = STATUS_OPEN
    /\ \/ clients[cid].meta_version # meta_version
       \/ meta_status # STATUS_OPEN
    /\ clients' = [clients EXCEPT ![cid].status = CLIENT_WITHDRAWN]
    /\ UNCHANGED <<meta_vars, bookie_vars, messages>>

(***************************************************************************)
(* ACTION: ClientStartsRecovery                                            *)
(*                                                                         *)
(* A client starts the recovery of a ledger that is not closed. In one     *)
(* atomic step it sets the status to in recovery, bumps the metadata       *)
(* version and sends a fencing LAC read to each bookie of the last         *)
(* fragment.                                                               *)
(***************************************************************************)

ClientStartsRecovery(cid) ==
    /\ clients[cid].status = Nil
    /\ meta_status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ meta_status'  = STATUS_IN_RECOVERY
    /\ meta_version' = meta_version + 1
    /\ LET last_fragment == LastElement(meta_fragments)
       IN /\ clients' = [clients EXCEPT
                    ![cid].status            = STATUS_IN_RECOVERY,
                    ![cid].meta_version      = meta_version + 1,
                    ![cid].meta_fragments    = meta_fragments,
                    ![cid].curr_fragment     = last_fragment,
                    ![cid].recovery_ensemble = last_fragment.ensemble]
          /\ SendMessages(FenceRequestMessages(clients[cid], last_fragment.ensemble))
    /\ UNCHANGED <<meta_fragments, meta_last_entry, bookie_vars>>

(***************************************************************************)
(* ACTION: ClientReceivesFencingReadLacResponse                            *)
(*                                                                         *)
(* A recovery client receives the LAC of a bookie it has fenced. The       *)
(* highest LAC received is where the recovery reads will start. The        *)
(* recovery phase can only proceed once the responses cover every possible *)
(* ack quorum of the fenced fragment.                                      *)
(***************************************************************************)

ClientReceivesFencingReadLacResponse(cid) ==
    /\ clients[cid].status = STATUS_IN_RECOVERY
    /\ \E msg \in DOMAIN messages :
        /\ ReceivableMsgOfType(msg, FenceResponseMessage)
        /\ msg.cid = cid
        /\ LET c        == clients[cid]
               \* the LAC is only used while the read/write back phase has not
               \* yet begun
               use_lac  == /\ c.curr_read_entry = Nil
                           /\ c.last_recoverable_entry = Nil
                           /\ c.pending_add_ops = {}
                           /\ msg.lac > c.lac
           IN clients' = [clients EXCEPT
                    ![cid].fenced = @ \union {msg.bookie},
                    ![cid].lac    = IF use_lac THEN msg.lac ELSE c.lac,
                    ![cid].lap    = IF use_lac THEN msg.lac ELSE c.lap]
        /\ MessageProcessed(msg)
    /\ UNCHANGED <<meta_vars, bookie_vars>>

(***************************************************************************)
(* ACTION: ClientSendsRecoveryReadRequests                                 *)
(*                                                                         *)
(* A recovery client reads the entries after its LAC, one at a time, from  *)
(* the ensemble of the fragment that hosts the entry.                      *)
(***************************************************************************)

ClientSendsRecoveryReadRequests(cid) ==
    /\ clients[cid].status = STATUS_IN_RECOVERY
    /\ clients[cid].curr_read_entry = Nil
    /\ clients[cid].last_recoverable_entry = Nil
    /\ clients[cid].pending_add_ops = {}
    /\ HasQuorumCoverage(clients[cid].fenced,
                         Cardinality(LastElement(clients[cid].meta_fragments).ensemble))
    /\ LET c        == clients[cid]
           entry_id == c.lap + 1
           fragment == FragmentOfEntryId(entry_id, c.meta_fragments)
       IN /\ clients' = [clients EXCEPT
                    ![cid].curr_read_entry   = entry_id,
                    ![cid].read_responses    = {},
                    ![cid].curr_fragment     = fragment,
                    ![cid].recovery_ensemble = fragment.ensemble]
          /\ SendMessages(ReadRequestMessages(c, entry_id, fragment.ensemble))
    /\ UNCHANGED <<meta_vars, bookie_vars>>

(***************************************************************************)
(* ACTION: ClientReceivesRecoveryReadResponse                              *)
(*                                                                         *)
(* A positive response makes the entry recoverable and it will be written  *)
(* back. Enough negative responses to cover every ack quorum prove that    *)
(* the entry was never acknowledged, so the previous entry is the last     *)
(* recoverable one. Anything else is inconclusive and more responses are   *)
(* awaited.                                                                *)
(***************************************************************************)

ClientReceivesRecoveryReadResponse(cid) ==
    /\ clients[cid].status = STATUS_IN_RECOVERY
    /\ \E msg \in DOMAIN messages :
        /\ ReceivableMsgOfType(msg, ReadResponseMessage)
        /\ msg.cid = cid
        /\ LET c         == clients[cid]
               \* a response of a read that has already been resolved, or a
               \* duplicate response of a bookie, is simply dropped
               counts    == /\ msg.entry_id = c.curr_read_entry
                            /\ msg.bookie \in c.recovery_ensemble
                            /\ \A r \in c.read_responses : r.bookie # msg.bookie
               responses == IF counts THEN c.read_responses \union {msg}
                                      ELSE c.read_responses
               status    == IF counts THEN ReadStatus(c, responses)
                                      ELSE NeedMoreResponses
           IN clients' = [clients EXCEPT
                    ![cid].read_responses =
                        IF status = NoSuchEntry THEN {} ELSE responses,
                    ![cid].curr_read_entry =
                        IF status = NoSuchEntry THEN Nil ELSE c.curr_read_entry,
                    ![cid].last_recoverable_entry =
                        IF status = NoSuchEntry
                        THEN msg.entry_id - 1
                        ELSE c.last_recoverable_entry]
        /\ MessageProcessed(msg)
    /\ UNCHANGED <<meta_vars, bookie_vars>>

(***************************************************************************)
(* ACTION: ClientWritesBackEntry                                           *)
(*                                                                         *)
(* A recovery client writes a recovered entry back to the ensemble of the  *)
(* fragment that hosts it. The write back uses the same acknowledgement    *)
(* and ensemble change mechanisms as a normal add.                         *)
(***************************************************************************)

ClientWritesBackEntry(cid) ==
    /\ clients[cid].status = STATUS_IN_RECOVERY
    /\ clients[cid].curr_read_entry # Nil
    /\ ReadStatus(clients[cid], clients[cid].read_responses) = OK
    /\ Cardinality(clients[cid].pending_add_ops) < InflightLimit
    /\ LET c        == clients[cid]
           entry    == (CHOOSE r \in c.read_responses : r.code = OK).entry
           fragment == c.curr_fragment
           op       == [entry       |-> entry,
                        fragment_id |-> fragment.id,
                        ensemble    |-> fragment.ensemble]
       IN /\ clients' = [clients EXCEPT
                    ![cid].curr_read_entry = Nil,
                    ![cid].read_responses  = {},
                    ![cid].lap             = entry.id,
                    ![cid].pending_add_ops = @ \union {op},
                    ![cid].confirmed       = @ @@ (entry.id :> {})]
          /\ SendMessages(AddEntryRequestMessages(c, entry, fragment.ensemble, TRUE))
    /\ UNCHANGED <<meta_vars, bookie_vars>>

(***************************************************************************)
(* ACTION: RecoveryClientClosesLedger                                      *)
(*                                                                         *)
(* Once the first unrecoverable entry has been found, and every recovered  *)
(* entry has been written back and acknowledged, the recovery client       *)
(* closes the ledger at the last recoverable entry. If it lost a metadata  *)
(* race then the recovery is aborted.                                      *)
(***************************************************************************)

RecoveryClientClosesLedger(cid) ==
    /\ clients[cid].status = STATUS_IN_RECOVERY
    /\ clients[cid].last_recoverable_entry # Nil
    /\ clients[cid].pending_add_ops = {}
    /\ clients[cid].lac = clients[cid].last_recoverable_entry
    /\ \/ /\ clients[cid].meta_version = meta_version
          /\ meta_status'     = STATUS_CLOSED
          /\ meta_last_entry' = clients[cid].last_recoverable_entry
          /\ meta_version'    = meta_version + 1
          /\ clients' = [clients EXCEPT ![cid].status       = STATUS_CLOSED,
                                        ![cid].meta_version = meta_version + 1]
          /\ UNCHANGED <<meta_fragments, bookie_vars, messages>>
       \/ /\ clients[cid].meta_version # meta_version
          /\ clients' = [clients EXCEPT ![cid].status = RECOVERY_ABORTED]
          /\ UNCHANGED <<meta_vars, bookie_vars, messages>>

(***************************************************************************)
(* Next state relation and specification                                   *)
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
(* Liveness: eventually no client is still trying to write to, or recover,  *)
(* the ledger.                                                             *)
(***************************************************************************)

Liveness ==
    <>[](\A cid \in Clients :
            clients[cid].status \notin {STATUS_OPEN, STATUS_IN_RECOVERY})

(***************************************************************************)
(* INVARIANT: NoDivergenceBetweenClientAndMetaData                         *)
(*                                                                         *)
(* An active client that believes it holds the current metadata version    *)
(* must have the same view of the ledger as the metadata store.            *)
(***************************************************************************)

NoDivergenceBetweenClientAndMetaData ==
    \A cid \in Clients :
        (/\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
         /\ clients[cid].meta_version = meta_version)
            => /\ clients[cid].meta_fragments = meta_fragments
               /\ (clients[cid].status = STATUS_OPEN => meta_status = STATUS_OPEN)
               /\ (clients[cid].status = STATUS_IN_RECOVERY =>
                        meta_status = STATUS_IN_RECOVERY)

(***************************************************************************)
(* INVARIANT: AllAckedEntriesAreReadable                                   *)
(*                                                                         *)
(* Every entry that has been acknowledged to an application must remain    *)
(* readable: it must be within the bounds of a closed ledger and it must   *)
(* be stored by enough bookies of the ensemble that hosts it that it can   *)
(* be read from any possible ack quorum.                                   *)
(***************************************************************************)

EntryIsReadable(entry_id) ==
    /\ meta_fragments # <<>>
    \* a closed ledger must not truncate an acknowledged entry
    /\ (meta_status = STATUS_CLOSED => entry_id <= meta_last_entry)
    /\ LET fragment    == FragmentOfEntryId(entry_id, meta_fragments)
           in_ensemble == BookiesWithEntry(fragment.ensemble, entry_id)
       IN \* the entry is still hosted by the ensemble it is assigned to and
          \* enough copies of it exist for it to survive the loss of any ack
          \* quorum
          /\ in_ensemble # {}
          /\ HasQuorumCoverage(BookiesWithEntry(Bookies, entry_id), WriteQuorum)
          \* once the ledger is closed, the entry can be read from any quorum
          \* of the ensemble that hosts it. While the ledger is still being
          \* written or recovered, a replacement ensemble can be one write back
          \* short of that (the recovering client still holds the entry and is
          \* rewriting it), which is why this is only required of a closed
          \* ledger.
          /\ (meta_status = STATUS_CLOSED =>
                 HasQuorumCoverage(in_ensemble, Cardinality(fragment.ensemble)))

AllAckedEntriesAreReadable ==
    \A cid \in Clients :
        \A entry_id \in 1..clients[cid].lac : EntryIsReadable(entry_id)

(***************************************************************************)
(* A state constraint that bounds the churn of an open ledger (the number   *)
(* of successive metadata updates while the ledger is not yet closed). It   *)
(* is only used to keep model checking of the accompanying configuration    *)
(* finite in time; it is not part of the specification.                     *)
(***************************************************************************)

StateConstraint == meta_version <= 2 \/ meta_status = STATUS_CLOSED

=============================================================================
