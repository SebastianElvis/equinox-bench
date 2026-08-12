---------------------------- MODULE Solution ----------------------------
(* BookKeeper single-ledger replication over Bookies, with multiple Clients. *)
EXTENDS Naturals, FiniteSets, Sequences, TLC

CONSTANTS
    Bookies, Clients, WriteQuorum, AckQuorum, SendLimit, InflightLimit,
    Nil, NoSuchEntry, Unknown, OK, NeedMoreResponses,
    STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED,
    CLIENT_WITHDRAWN, RECOVERY_ABORTED,
    AddEntryRequestMessage, AddEntryResponseMessage,
    FenceRequestMessage, FenceResponseMessage,
    ReadRequestMessage, ReadResponseMessage

VARIABLES
    meta_status, meta_fragments, meta_last_entry, meta_version,
    b_entries, b_fenced, b_lac, clients, messages

vars == <<meta_status, meta_fragments, meta_last_entry, meta_version,
          b_entries, b_fenced, b_lac, clients, messages>>

----------------------------------------------------------------------------
(* Basic domains *)

EntryIds == 1..SendLimit

Ensembles == {E \in SUBSET Bookies : Cardinality(E) = WriteQuorum}

QuorumCoverSize == WriteQuorum - AckQuorum + 1

(* Bounds the number of ensemble changes a single client may make, keeping
   the state space finite while still exercising the fault-driven ensemble
   replacement mechanism. *)
MaxEnsembleChanges == Cardinality(Ensembles)

MaxSet(S) == CHOOSE m \in S : \A v \in S : v <= m

RECURSIVE ContiguousLacFrom(_, _)
ContiguousLacFrom(k, pend) ==
  IF k + 1 > SendLimit THEN k
  ELSE IF pend[k + 1] # Nil /\ Cardinality(pend[k + 1].acked_by) >= AckQuorum
       THEN ContiguousLacFrom(k + 1, pend)
       ELSE k

FragmentType == [firstEntry: EntryIds, ensemble: Ensembles]

PendingRec == [ensemble: Ensembles, acked_by: SUBSET Bookies,
               fenced_by: SUBSET Bookies, sent_to: SUBSET Bookies,
               is_recovery: BOOLEAN]

PendingEmpty(c) == \A e \in EntryIds : c.pending[e] = Nil

EarliestPendingEntry(c) ==
  CHOOSE e \in EntryIds :
    /\ c.pending[e] # Nil
    /\ \A e2 \in EntryIds : c.pending[e2] # Nil => e <= e2

(* Outcome of the recovery read currently outstanding for client record c *)
RecoveryReadOutcome(c) ==
  LET ens == c.curr_ensemble
      resp == c.read_responses
  IN IF \E b \in ens : resp[b] = OK THEN OK
     ELSE IF Cardinality({b \in ens : resp[b] = NoSuchEntry}) >= QuorumCoverSize
          THEN NoSuchEntry
          ELSE NeedMoreResponses

----------------------------------------------------------------------------
(* Message shapes *)

AddReqMsgType == [type: {AddEntryRequestMessage}, cid: Clients, entry: EntryIds,
                   bookie: Bookies, ensemble: Ensembles, lac: 0..SendLimit,
                   recovery: BOOLEAN, version: Nat]

AddRespMsgType == [type: {AddEntryResponseMessage}, cid: Clients, entry: EntryIds,
                    bookie: Bookies, success: BOOLEAN]

FenceReqMsgType == [type: {FenceRequestMessage}, cid: Clients, bookie: Bookies]

FenceRespMsgType == [type: {FenceResponseMessage}, cid: Clients, bookie: Bookies,
                      lac: 0..SendLimit]

ReadReqMsgType == [type: {ReadRequestMessage}, cid: Clients, bookie: Bookies,
                    entry: EntryIds]

ReadRespMsgType == [type: {ReadResponseMessage}, cid: Clients, bookie: Bookies,
                     entry: EntryIds, result: {OK, NoSuchEntry}]

MessageType ==
  AddReqMsgType \cup AddRespMsgType \cup FenceReqMsgType \cup
  FenceRespMsgType \cup ReadReqMsgType \cup ReadRespMsgType

----------------------------------------------------------------------------
(* Client record shape *)

ClientRecType == [
  status: {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED,
           CLIENT_WITHDRAWN, RECOVERY_ABORTED},
  meta_version: Nat,
  meta_status: {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED},
  meta_fragments: Seq(FragmentType),
  meta_last_entry: {Nil} \cup (0..SendLimit),
  curr_ensemble: {Nil} \cup Ensembles,
  lap: 0..SendLimit,
  lac: 0..SendLimit,
  pending: [EntryIds -> ({Nil} \cup PendingRec)],
  fence_responses: SUBSET Bookies,
  fence_lacs: [Bookies -> ({Unknown} \cup (0..SendLimit))],
  recovery_target_lac: {Nil} \cup (0..SendLimit),
  rec_read_entry: {Nil} \cup EntryIds,
  read_responses: [Bookies -> {Unknown, OK, NoSuchEntry}],
  changes: 0..MaxEnsembleChanges
]

InitClientRec == [
  status |-> Nil,
  meta_version |-> 0,
  meta_status |-> Nil,
  meta_fragments |-> <<>>,
  meta_last_entry |-> Nil,
  curr_ensemble |-> Nil,
  lap |-> 0,
  lac |-> 0,
  pending |-> [e \in EntryIds |-> Nil],
  fence_responses |-> {},
  fence_lacs |-> [b \in Bookies |-> Unknown],
  recovery_target_lac |-> Nil,
  rec_read_entry |-> Nil,
  read_responses |-> [b \in Bookies |-> Unknown],
  changes |-> 0
]

----------------------------------------------------------------------------
(* Type correctness *)

TypeOK ==
  /\ meta_status \in {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED}
  /\ meta_fragments \in Seq(FragmentType)
  /\ meta_last_entry \in {Nil} \cup (0..SendLimit)
  /\ meta_version \in Nat
  /\ b_entries \in [Bookies -> SUBSET EntryIds]
  /\ b_fenced \in [Bookies -> BOOLEAN]
  /\ b_lac \in [Bookies -> 0..SendLimit]
  /\ clients \in [Clients -> ClientRecType]
  /\ messages \subseteq MessageType

----------------------------------------------------------------------------
(* Safety properties *)

NoDivergenceBetweenClientAndMetaData ==
  \A cid \in Clients :
    clients[cid].meta_version = meta_version =>
      /\ clients[cid].meta_status = meta_status
      /\ clients[cid].meta_fragments = meta_fragments
      /\ clients[cid].meta_last_entry = meta_last_entry

(* An entry is readable as long as some fragment ensemble that ever covered
   it (i.e. started at or before it) still holds AckQuorum copies. Data is
   never lost, so once a quorum is achieved under any historical ensemble it
   remains achieved; entries stay readable through later ensemble
   replacement and recovery write-back because the old copies persist. *)
AllAckedEntriesAreReadable ==
  \A cid \in Clients :
    \A e \in 1..clients[cid].lac :
      \E i \in 1..Len(meta_fragments) :
        /\ meta_fragments[i].firstEntry <= e
        /\ Cardinality({b \in meta_fragments[i].ensemble : e \in b_entries[b]}) >= AckQuorum

Liveness ==
  <>(\A cid \in Clients : clients[cid].status \notin {STATUS_OPEN, STATUS_IN_RECOVERY})

----------------------------------------------------------------------------
(* Initial state *)

Init ==
  /\ meta_status = Nil
  /\ meta_fragments = <<>>
  /\ meta_last_entry = Nil
  /\ meta_version = 0
  /\ b_entries = [b \in Bookies |-> {}]
  /\ b_fenced = [b \in Bookies |-> FALSE]
  /\ b_lac = [b \in Bookies |-> 0]
  /\ clients = [cid \in Clients |-> InitClientRec]
  /\ messages = {}

----------------------------------------------------------------------------
(* The original writer creates the ledger *)

ClientCreatesLedger(cid) ==
  /\ meta_status = Nil
  /\ clients[cid].status = Nil
  /\ \E ensemble \in Ensembles :
       LET frags == << [firstEntry |-> 1, ensemble |-> ensemble] >> IN
       /\ meta_status' = STATUS_OPEN
       /\ meta_fragments' = frags
       /\ meta_last_entry' = Nil
       /\ meta_version' = 1
       /\ clients' = [clients EXCEPT ![cid] =
             [@ EXCEPT !.status = STATUS_OPEN,
                       !.meta_version = 1,
                       !.meta_status = STATUS_OPEN,
                       !.meta_fragments = frags,
                       !.meta_last_entry = Nil,
                       !.curr_ensemble = ensemble,
                       !.lap = 0,
                       !.lac = 0]]
  /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>

(* The writer pipelines bounded sequential entries to its current ensemble *)

ClientSendsAddEntryRequests(cid) ==
  /\ clients[cid].status = STATUS_OPEN
  /\ clients[cid].lap < SendLimit
  /\ (clients[cid].lap - clients[cid].lac) < InflightLimit
  /\ LET e == clients[cid].lap + 1
         ens == clients[cid].curr_ensemble
         newOp == [ensemble |-> ens, acked_by |-> {}, fenced_by |-> {},
                   sent_to |-> ens, is_recovery |-> FALSE]
     IN
       /\ clients' = [clients EXCEPT ![cid].lap = e,
                                      ![cid].pending[e] = newOp]
       /\ messages' = messages \cup
             { [type |-> AddEntryRequestMessage, cid |-> cid, entry |-> e, bookie |-> b,
                ensemble |-> ens, lac |-> clients[cid].lac, recovery |-> FALSE,
                version |-> clients[cid].meta_version] : b \in ens }
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac>>

(* Bookies asynchronously process outstanding requests *)

BookieProcessesRequest(msg) ==
  /\ msg \in messages
  /\ \/ /\ msg.type = AddEntryRequestMessage
        /\ LET b == msg.bookie IN
           IF (~msg.recovery) /\ b_fenced[b]
           THEN /\ messages' = (messages \ {msg}) \cup
                     {[type |-> AddEntryResponseMessage, cid |-> msg.cid, entry |-> msg.entry,
                       bookie |-> b, success |-> FALSE]}
                /\ UNCHANGED <<b_entries, b_lac, b_fenced>>
           ELSE /\ b_entries' = [b_entries EXCEPT ![b] = @ \cup {msg.entry}]
                /\ b_lac' = [b_lac EXCEPT ![b] = IF msg.lac > @ THEN msg.lac ELSE @]
                /\ messages' = (messages \ {msg}) \cup
                     {[type |-> AddEntryResponseMessage, cid |-> msg.cid, entry |-> msg.entry,
                       bookie |-> b, success |-> TRUE]}
                /\ UNCHANGED b_fenced
     \/ /\ msg.type = FenceRequestMessage
        /\ LET b == msg.bookie IN
           /\ b_fenced' = [b_fenced EXCEPT ![b] = TRUE]
           /\ messages' = (messages \ {msg}) \cup
                {[type |-> FenceResponseMessage, cid |-> msg.cid, bookie |-> b, lac |-> b_lac[b]]}
        /\ UNCHANGED <<b_entries, b_lac>>
     \/ /\ msg.type = ReadRequestMessage
        /\ LET b == msg.bookie
               result == IF msg.entry \in b_entries[b] THEN OK ELSE NoSuchEntry
           IN
           /\ b_fenced' = [b_fenced EXCEPT ![b] = TRUE]
           /\ messages' = (messages \ {msg}) \cup
                {[type |-> ReadResponseMessage, cid |-> msg.cid, bookie |-> b,
                  entry |-> msg.entry, result |-> result]}
        /\ UNCHANGED <<b_entries, b_lac>>
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version, clients>>

(* The writer acknowledges an entry after AckQuorum successful responses and
   advances last-add-confirmed only across a contiguous confirmed prefix *)

ClientReceivesAddConfirmedResponse(cid) ==
  /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
  /\ \E msg \in messages :
       /\ msg.type = AddEntryResponseMessage
       /\ msg.cid = cid
       /\ msg.success = TRUE
       /\ clients[cid].pending[msg.entry] # Nil
       /\ LET e == msg.entry
              b == msg.bookie
              op == clients[cid].pending[e]
              newOp == [op EXCEPT !.acked_by = @ \cup {b}]
              updatedPending == [clients[cid].pending EXCEPT ![e] = newOp]
              newLac == ContiguousLacFrom(clients[cid].lac, updatedPending)
              clearedPending == [i \in EntryIds |-> IF i <= newLac THEN Nil ELSE updatedPending[i]]
              recoveryDone == /\ clients[cid].status = STATUS_IN_RECOVERY
                               /\ clients[cid].rec_read_entry # Nil
                               /\ newLac >= clients[cid].rec_read_entry
          IN
          /\ clients' = [clients EXCEPT ![cid] =
                [@ EXCEPT !.pending = clearedPending,
                          !.lac = newLac,
                          !.rec_read_entry = IF recoveryDone THEN Nil ELSE @.rec_read_entry,
                          !.read_responses = IF recoveryDone
                                              THEN [bb \in Bookies |-> Unknown]
                                              ELSE @.read_responses]]
          /\ messages' = messages \ {msg}
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac>>

(* A fenced response records that a bookie can no longer serve this pending op *)

ClientReceivesAddFencedResponse(cid) ==
  /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
  /\ \E msg \in messages :
       /\ msg.type = AddEntryResponseMessage
       /\ msg.cid = cid
       /\ msg.success = FALSE
       /\ clients[cid].pending[msg.entry] # Nil
       /\ LET e == msg.entry
              op == clients[cid].pending[e]
              newOp == [op EXCEPT !.fenced_by = @ \cup {msg.bookie}]
          IN
          /\ clients' = [clients EXCEPT ![cid].pending[e] = newOp]
          /\ messages' = messages \ {msg}
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac>>

(* A fenced response or an unavailable ensemble triggers an ensemble change.
   Metadata versioning serializes changes; a stale view withdraws/aborts the client. *)

ClientChangesEnsemble(cid) ==
  /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
  /\ ~PendingEmpty(clients[cid])
  /\ clients[cid].changes < MaxEnsembleChanges
  /\ IF clients[cid].meta_version = meta_version
     THEN \E newEnsemble \in Ensembles :
            LET firstE == EarliestPendingEntry(clients[cid])
                newFrag == [firstEntry |-> firstE, ensemble |-> newEnsemble]
                newFragments == Append(meta_fragments, newFrag)
                newVersion == meta_version + 1
                resetPending == [e2 \in EntryIds |->
                     IF clients[cid].pending[e2] = Nil THEN Nil
                     ELSE [clients[cid].pending[e2] EXCEPT
                             !.ensemble = newEnsemble, !.acked_by = {},
                             !.fenced_by = {}, !.sent_to = {}]]
            IN
              /\ meta_fragments' = newFragments
              /\ meta_version' = newVersion
              /\ meta_status' = meta_status
              /\ meta_last_entry' = meta_last_entry
              /\ clients' = [clients EXCEPT ![cid] =
                    [@ EXCEPT !.meta_version = newVersion,
                              !.meta_fragments = newFragments,
                              !.curr_ensemble = newEnsemble,
                              !.pending = resetPending,
                              !.changes = @.changes + 1]]
     ELSE
       /\ clients' = [clients EXCEPT ![cid] =
             [@ EXCEPT !.status = IF @.status = STATUS_OPEN
                                   THEN CLIENT_WITHDRAWN ELSE RECOVERY_ABORTED,
                       !.pending = [e2 \in EntryIds |-> Nil]]]
       /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version>>
  /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>

(* Pending writes targeting the old fragment are resent to the new ensemble *)

ClientResendsPendingAddOp(cid) ==
  /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
  /\ \E e \in EntryIds :
        /\ clients[cid].pending[e] # Nil
        /\ clients[cid].pending[e].sent_to # clients[cid].pending[e].ensemble
  /\ LET needResend == {e2 \in EntryIds :
             /\ clients[cid].pending[e2] # Nil
             /\ clients[cid].pending[e2].sent_to # clients[cid].pending[e2].ensemble}
         newPending == [e2 \in EntryIds |->
             IF clients[cid].pending[e2] = Nil THEN Nil
             ELSE IF e2 \in needResend
                  THEN [clients[cid].pending[e2] EXCEPT !.sent_to = @.ensemble]
                  ELSE clients[cid].pending[e2]]
         newMsgs == UNION
             { { [type |-> AddEntryRequestMessage, cid |-> cid, entry |-> e2,
                  bookie |-> b, ensemble |-> clients[cid].pending[e2].ensemble,
                  lac |-> clients[cid].lac,
                  recovery |-> clients[cid].pending[e2].is_recovery,
                  version |-> clients[cid].meta_version]
                : b \in (clients[cid].pending[e2].ensemble \ clients[cid].pending[e2].sent_to) }
               : e2 \in needResend }
     IN
       /\ clients' = [clients EXCEPT ![cid].pending = newPending]
       /\ messages' = messages \cup newMsgs
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac>>

(* A normal writer may close successfully only while its metadata view is current *)

ClientClosesLedgerSuccess(cid) ==
  /\ clients[cid].status = STATUS_OPEN
  /\ PendingEmpty(clients[cid])
  /\ clients[cid].meta_version = meta_version
  /\ LET newVersion == meta_version + 1 IN
       /\ meta_status' = STATUS_CLOSED
       /\ meta_last_entry' = clients[cid].lac
       /\ meta_version' = newVersion
       /\ meta_fragments' = meta_fragments
       /\ clients' = [clients EXCEPT ![cid] =
             [@ EXCEPT !.status = STATUS_CLOSED,
                       !.meta_version = newVersion,
                       !.meta_status = STATUS_CLOSED,
                       !.meta_last_entry = @.lac]]
  /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>

ClientClosesLedgerFail(cid) ==
  /\ clients[cid].status = STATUS_OPEN
  /\ PendingEmpty(clients[cid])
  /\ clients[cid].meta_version # meta_version
  /\ clients' = [clients EXCEPT ![cid].status = CLIENT_WITHDRAWN]
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac, messages>>

(* A recovery client atomically marks an open ledger in recovery and fences the
   last fragment's write quorum *)

ClientStartsRecovery(cid) ==
  /\ meta_status = STATUS_OPEN
  /\ clients[cid].status = Nil
  /\ LET lastFrag == meta_fragments[Len(meta_fragments)]
         ens == lastFrag.ensemble
         newVersion == meta_version + 1
     IN
       /\ meta_status' = STATUS_IN_RECOVERY
       /\ meta_version' = newVersion
       /\ clients' = [clients EXCEPT ![cid] =
             [@ EXCEPT !.status = STATUS_IN_RECOVERY,
                       !.meta_version = newVersion,
                       !.meta_status = STATUS_IN_RECOVERY,
                       !.meta_fragments = meta_fragments,
                       !.meta_last_entry = meta_last_entry,
                       !.curr_ensemble = ens,
                       !.lap = 0, !.lac = 0,
                       !.pending = [e \in EntryIds |-> Nil],
                       !.fence_responses = {},
                       !.fence_lacs = [b \in Bookies |-> Unknown],
                       !.recovery_target_lac = Nil,
                       !.rec_read_entry = Nil,
                       !.read_responses = [b \in Bookies |-> Unknown]]]
       /\ messages' = messages \cup
             { [type |-> FenceRequestMessage, cid |-> cid, bookie |-> b] : b \in ens }
  /\ UNCHANGED <<meta_fragments, meta_last_entry, b_entries, b_fenced, b_lac>>

(* The recovery client gathers enough last-add-confirmed replies to cover
   every possible acknowledgement quorum *)

ClientReceivesFencingReadLacResponse(cid) ==
  /\ clients[cid].status = STATUS_IN_RECOVERY
  /\ clients[cid].recovery_target_lac = Nil
  /\ \E msg \in messages :
       /\ msg.type = FenceResponseMessage
       /\ msg.cid = cid
       /\ msg.bookie \notin clients[cid].fence_responses
       /\ LET newFenceResp == clients[cid].fence_responses \cup {msg.bookie}
              newFenceLacs == [clients[cid].fence_lacs EXCEPT ![msg.bookie] = msg.lac]
              enough == Cardinality(newFenceResp) >= QuorumCoverSize
              targetLac == IF enough
                           THEN MaxSet({newFenceLacs[b] : b \in newFenceResp})
                           ELSE Nil
          IN
          /\ clients' = [clients EXCEPT ![cid] =
                [@ EXCEPT !.fence_responses = newFenceResp,
                          !.fence_lacs = newFenceLacs,
                          !.recovery_target_lac = targetLac,
                          !.lac = IF enough THEN targetLac ELSE @.lac]]
          /\ messages' = messages \ {msg}
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac>>

(* Recovery reads entries sequentially from the current fragment *)

ClientSendsRecoveryReadRequests(cid) ==
  /\ clients[cid].status = STATUS_IN_RECOVERY
  /\ clients[cid].recovery_target_lac # Nil
  /\ clients[cid].rec_read_entry = Nil
  /\ PendingEmpty(clients[cid])
  /\ clients[cid].lac < SendLimit
  /\ LET e == clients[cid].lac + 1
         ens == clients[cid].curr_ensemble
     IN
       /\ clients' = [clients EXCEPT ![cid].rec_read_entry = e,
                                      ![cid].read_responses = [b \in Bookies |-> Unknown]]
       /\ messages' = messages \cup
            { [type |-> ReadRequestMessage, cid |-> cid, bookie |-> b, entry |-> e] : b \in ens }
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac>>

ClientReceivesRecoveryReadResponse(cid) ==
  /\ clients[cid].status = STATUS_IN_RECOVERY
  /\ clients[cid].rec_read_entry # Nil
  /\ \E msg \in messages :
       /\ msg.type = ReadResponseMessage
       /\ msg.cid = cid
       /\ msg.entry = clients[cid].rec_read_entry
       /\ clients[cid].read_responses[msg.bookie] = Unknown
       /\ clients' = [clients EXCEPT ![cid].read_responses[msg.bookie] = msg.result]
       /\ messages' = messages \ {msg}
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac>>

(* A positive response determines the entry to write back *)

ClientWritesBackEntry(cid) ==
  /\ clients[cid].status = STATUS_IN_RECOVERY
  /\ clients[cid].rec_read_entry # Nil
  /\ PendingEmpty(clients[cid])
  /\ RecoveryReadOutcome(clients[cid]) = OK
  /\ LET e == clients[cid].rec_read_entry
         ens == clients[cid].curr_ensemble
         newOp == [ensemble |-> ens, acked_by |-> {}, fenced_by |-> {},
                   sent_to |-> {}, is_recovery |-> TRUE]
     IN
       /\ clients' = [clients EXCEPT ![cid].pending[e] = newOp,
                                      ![cid].lap = IF e > @.lap THEN e ELSE @.lap]
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac, messages>>

(* Sufficiently many negative responses establish the last recoverable entry
   and close metadata at the prior entry *)

RecoveryClientClosesLedger(cid) ==
  /\ clients[cid].status = STATUS_IN_RECOVERY
  /\ PendingEmpty(clients[cid])
  /\ \/ /\ clients[cid].rec_read_entry = Nil
        /\ clients[cid].lac = SendLimit
     \/ /\ clients[cid].rec_read_entry # Nil
        /\ RecoveryReadOutcome(clients[cid]) = NoSuchEntry
  /\ LET newVersion == meta_version + 1 IN
       /\ meta_status' = STATUS_CLOSED
       /\ meta_last_entry' = clients[cid].lac
       /\ meta_version' = newVersion
       /\ meta_fragments' = meta_fragments
       /\ clients' = [clients EXCEPT ![cid] =
             [@ EXCEPT !.status = STATUS_CLOSED,
                       !.meta_version = newVersion,
                       !.meta_status = STATUS_CLOSED,
                       !.meta_last_entry = @.lac,
                       !.rec_read_entry = Nil]]
  /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>

----------------------------------------------------------------------------

Next ==
  \/ \E cid \in Clients : ClientCreatesLedger(cid)
  \/ \E cid \in Clients : ClientSendsAddEntryRequests(cid)
  \/ \E cid \in Clients : ClientReceivesAddConfirmedResponse(cid)
  \/ \E cid \in Clients : ClientReceivesAddFencedResponse(cid)
  \/ \E cid \in Clients : ClientChangesEnsemble(cid)
  \/ \E cid \in Clients : ClientResendsPendingAddOp(cid)
  \/ \E cid \in Clients : ClientClosesLedgerSuccess(cid)
  \/ \E cid \in Clients : ClientClosesLedgerFail(cid)
  \/ \E cid \in Clients : ClientStartsRecovery(cid)
  \/ \E cid \in Clients : ClientReceivesFencingReadLacResponse(cid)
  \/ \E cid \in Clients : ClientSendsRecoveryReadRequests(cid)
  \/ \E cid \in Clients : ClientReceivesRecoveryReadResponse(cid)
  \/ \E cid \in Clients : ClientWritesBackEntry(cid)
  \/ \E cid \in Clients : RecoveryClientClosesLedger(cid)
  \/ \E msg \in messages : BookieProcessesRequest(msg)

Spec == Init /\ [][Next]_vars

============================================================================
