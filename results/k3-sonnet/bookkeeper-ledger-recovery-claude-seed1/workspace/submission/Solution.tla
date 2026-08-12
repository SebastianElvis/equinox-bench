---------------------------- MODULE Solution ----------------------------
(* A model of one Apache BookKeeper ledger replicated over Bookies, with   *)
(* multiple Clients acting as original writer or as recovery coordinator. *)
EXTENDS Naturals, FiniteSets, Sequences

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

ASSUME WriteQuorum \in Nat /\ AckQuorum \in Nat /\ SendLimit \in Nat \ {0}
       /\ InflightLimit \in Nat \ {0}
       /\ AckQuorum >= 1 /\ AckQuorum <= WriteQuorum
       /\ WriteQuorum <= Cardinality(Bookies)

vars == <<meta_status, meta_fragments, meta_last_entry, meta_version,
          b_entries, b_fenced, b_lac, clients, messages>>

-----------------------------------------------------------------------------
(* Helpers *)

EntryIds == 1..SendLimit
RecoveryEntryIds == 1..(SendLimit + 1)

FencedResult == "Fenced"

Ensembles == {E \in SUBSET Bookies : Cardinality(E) = WriteQuorum}

MaxSet(S) == CHOOSE m \in S : \A x \in S : x <= m
MinSet(S) == CHOOSE m \in S : \A x \in S : m <= x

LastFragment(frags) == frags[Len(frags)]

FragmentForEntry(frags, e) ==
    LET idxs == {i \in 1..Len(frags) : frags[i].startEntry <= e}
    IN frags[MaxSet(idxs)]

CurrentEnsemble(cid) == LastFragment(clients[cid].metaFragments).ensemble

AdvanceLac(pa, pushedUpTo) ==
    MaxSet({n \in 0..pushedUpTo : \A k \in 1..n : pa[k].confirmed})

EmptyPending == [active |-> FALSE, confirmed |-> FALSE, isRecovery |-> FALSE,
                  ensemble |-> {}, ackers |-> {}, failedBookies |-> {}]

InitClient == [
    status |-> Nil,
    metaVersion |-> 0,
    metaFragments |-> <<>>,
    pendingAdds |-> [e \in EntryIds |-> EmptyPending],
    lastAddPushed |-> 0,
    lastAddConfirmed |-> 0,
    fenceAckers |-> {},
    fenceLacs |-> [b \in Bookies |-> 0],
    recEntry |-> 0,
    recPositive |-> {},
    recNegative |-> {},
    recStatus |-> Unknown,
    recRequested |-> FALSE
]

-----------------------------------------------------------------------------
(* Type correctness *)

FragmentRecs == [startEntry: EntryIds, ensemble: SUBSET Bookies]

PendingRecs == [active: BOOLEAN, confirmed: BOOLEAN, isRecovery: BOOLEAN,
                 ensemble: SUBSET Bookies, ackers: SUBSET Bookies,
                 failedBookies: SUBSET Bookies]

ClientRecs == [
    status: {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED,
              CLIENT_WITHDRAWN, RECOVERY_ABORTED},
    metaVersion: Nat,
    metaFragments: Seq(FragmentRecs),
    pendingAdds: [EntryIds -> PendingRecs],
    lastAddPushed: 0..SendLimit,
    lastAddConfirmed: 0..SendLimit,
    fenceAckers: SUBSET Bookies,
    fenceLacs: [Bookies -> 0..SendLimit],
    recEntry: 0..(SendLimit + 1),
    recPositive: SUBSET Bookies,
    recNegative: SUBSET Bookies,
    recStatus: {Unknown, NeedMoreResponses, OK, NoSuchEntry},
    recRequested: BOOLEAN
]

AddReqMsgs == [type: {AddEntryRequestMessage}, cid: Clients, bookie: Bookies,
                entryId: EntryIds, lac: 0..SendLimit, isRecovery: BOOLEAN]
AddRespMsgs == [type: {AddEntryResponseMessage}, cid: Clients, bookie: Bookies,
                 entryId: EntryIds, result: {OK, FencedResult}]
FenceReqMsgs == [type: {FenceRequestMessage}, cid: Clients, bookie: Bookies]
FenceRespMsgs == [type: {FenceResponseMessage}, cid: Clients, bookie: Bookies,
                    lac: 0..SendLimit]
ReadReqMsgs == [type: {ReadRequestMessage}, cid: Clients, bookie: Bookies,
                  entryId: RecoveryEntryIds]
ReadRespMsgs == [type: {ReadResponseMessage}, cid: Clients, bookie: Bookies,
                   entryId: RecoveryEntryIds, result: {OK, NoSuchEntry}]

TypeOK ==
    /\ meta_status \in {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED}
    /\ meta_fragments \in Seq(FragmentRecs)
    /\ meta_last_entry \in {Nil} \cup (0..SendLimit)
    /\ meta_version \in Nat
    /\ b_entries \in [Bookies -> SUBSET EntryIds]
    /\ b_fenced \in [Bookies -> BOOLEAN]
    /\ b_lac \in [Bookies -> 0..SendLimit]
    /\ clients \in [Clients -> ClientRecs]
    /\ messages \subseteq (AddReqMsgs \cup AddRespMsgs \cup FenceReqMsgs \cup
                            FenceRespMsgs \cup ReadReqMsgs \cup ReadRespMsgs)

-----------------------------------------------------------------------------
(* Initial state *)

Init ==
    /\ meta_status = Nil
    /\ meta_fragments = <<>>
    /\ meta_last_entry = Nil
    /\ meta_version = 0
    /\ b_entries = [b \in Bookies |-> {}]
    /\ b_fenced = [b \in Bookies |-> FALSE]
    /\ b_lac = [b \in Bookies |-> 0]
    /\ clients = [c \in Clients |-> InitClient]
    /\ messages = {}

-----------------------------------------------------------------------------
(* Original-writer actions *)

ClientCreatesLedger(cid) ==
    /\ meta_status = Nil
    /\ clients[cid].status = Nil
    /\ \E E \in Ensembles :
         LET frag == [startEntry |-> 1, ensemble |-> E] IN
         /\ meta_status' = STATUS_OPEN
         /\ meta_fragments' = <<frag>>
         /\ meta_version' = 1
         /\ clients' = [clients EXCEPT ![cid] = [@ EXCEPT
                !.status = STATUS_OPEN, !.metaVersion = 1,
                !.metaFragments = <<frag>>]]
    /\ meta_last_entry' = Nil
    /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>

ClientSendsAddEntryRequests(cid) ==
    /\ clients[cid].status = STATUS_OPEN
    /\ clients[cid].metaVersion = meta_version
    /\ clients[cid].lastAddPushed < SendLimit
    /\ Cardinality({e \in EntryIds : clients[cid].pendingAdds[e].active}) < InflightLimit
    /\ LET e == clients[cid].lastAddPushed + 1
           ens == CurrentEnsemble(cid)
       IN /\ clients' = [clients EXCEPT ![cid] = [@ EXCEPT
                !.lastAddPushed = e,
                !.pendingAdds = [@ EXCEPT ![e] =
                    [active |-> TRUE, confirmed |-> FALSE, isRecovery |-> FALSE,
                     ensemble |-> ens, ackers |-> {}, failedBookies |-> {}]]]]
          /\ messages' = messages \cup
               { [type |-> AddEntryRequestMessage, cid |-> cid, bookie |-> bk,
                  entryId |-> e, lac |-> clients[cid].lastAddConfirmed,
                  isRecovery |-> FALSE] : bk \in ens }
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                    b_entries, b_fenced, b_lac>>

ClientReceivesAddConfirmedResponse(cid) ==
    \E msg \in messages :
      LET e == msg.entryId
          pa == clients[cid].pendingAdds
      IN
      /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
      /\ msg.type = AddEntryResponseMessage
      /\ msg.cid = cid
      /\ msg.result = OK
      /\ pa[e].active
      /\ msg.bookie \in pa[e].ensemble
      /\ msg.bookie \notin pa[e].ackers
      /\ LET newAckers == pa[e].ackers \cup {msg.bookie}
             nowConfirmed == Cardinality(newAckers) >= AckQuorum
             paAfterAck == [pa EXCEPT ![e].ackers = newAckers,
                                       ![e].active = IF nowConfirmed THEN FALSE ELSE @,
                                       ![e].confirmed = IF nowConfirmed THEN TRUE ELSE @]
         IN clients' = [clients EXCEPT ![cid] =
              IF ~nowConfirmed THEN [@ EXCEPT !.pendingAdds = paAfterAck]
              ELSE IF clients[cid].status = STATUS_OPEN THEN
                [@ EXCEPT !.pendingAdds = paAfterAck,
                          !.lastAddConfirmed = AdvanceLac(paAfterAck, @.lastAddPushed)]
              ELSE
                [@ EXCEPT !.pendingAdds = paAfterAck,
                          !.recEntry = @.recEntry + 1,
                          !.recPositive = {}, !.recNegative = {},
                          !.recStatus = Unknown, !.recRequested = FALSE]]
      /\ messages' = messages \ {msg}
      /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                      b_entries, b_fenced, b_lac>>

ClientReceivesAddFencedResponse(cid) ==
    \E msg \in messages :
      LET e == msg.entryId
          pa == clients[cid].pendingAdds
      IN
      /\ clients[cid].status = STATUS_OPEN
      /\ msg.type = AddEntryResponseMessage
      /\ msg.cid = cid
      /\ msg.result = FencedResult
      /\ pa[e].active
      /\ msg.bookie \in pa[e].ensemble
      /\ msg.bookie \notin pa[e].failedBookies
      /\ clients' = [clients EXCEPT ![cid].pendingAdds[e].failedBookies = @ \cup {msg.bookie}]
      /\ messages' = messages \ {msg}
      /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                      b_entries, b_fenced, b_lac>>

ClientChangesEnsemble(cid) ==
    /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ clients[cid].metaVersion = meta_version
    /\ LET pa == clients[cid].pendingAdds
           ens == CurrentEnsemble(cid)
           activeEntries == {e \in EntryIds : pa[e].active /\ pa[e].ensemble = ens}
       IN /\ activeEntries # {}
          /\ LET bad == UNION {pa[e].failedBookies : e \in activeEntries} IN
             \E replaceSet \in SUBSET ens :
               /\ bad \subseteq replaceSet
               /\ replaceSet # {}
               /\ \E newBookies \in SUBSET (Bookies \ ens) :
                    /\ Cardinality(newBookies) = Cardinality(replaceSet)
                    /\ LET newEns == (ens \ replaceSet) \cup newBookies
                           newFrag == [startEntry |-> MinSet(activeEntries), ensemble |-> newEns]
                       IN /\ meta_fragments' = Append(meta_fragments, newFrag)
                          /\ meta_version' = meta_version + 1
                          /\ clients' = [clients EXCEPT ![cid] = [@ EXCEPT
                                !.metaVersion = meta_version + 1,
                                !.metaFragments = Append(meta_fragments, newFrag)]]
    /\ UNCHANGED <<meta_status, meta_last_entry, b_entries, b_fenced, b_lac, messages>>

ClientResendsPendingAddOp(cid) ==
    /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ LET pa == clients[cid].pendingAdds
           ens == CurrentEnsemble(cid)
           stale == {e \in EntryIds : pa[e].active /\ pa[e].ensemble # ens}
       IN /\ stale # {}
          /\ LET paNew == [e \in EntryIds |->
                    IF e \in stale
                    THEN [pa[e] EXCEPT !.ensemble = ens, !.ackers = {}, !.failedBookies = {}]
                    ELSE pa[e]]
                 newMsgs == UNION
                    { { [type |-> AddEntryRequestMessage, cid |-> cid, bookie |-> bk,
                         entryId |-> e, lac |-> clients[cid].lastAddConfirmed,
                         isRecovery |-> pa[e].isRecovery] : bk \in ens }
                      : e \in stale }
             IN /\ clients' = [clients EXCEPT ![cid].pendingAdds = paNew]
                /\ messages' = messages \cup newMsgs
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                    b_entries, b_fenced, b_lac>>

ClientClosesLedgerSuccess(cid) ==
    /\ clients[cid].status = STATUS_OPEN
    /\ clients[cid].metaVersion = meta_version
    /\ clients[cid].lastAddConfirmed = clients[cid].lastAddPushed
    /\ \A e \in EntryIds : ~clients[cid].pendingAdds[e].active
    /\ meta_status' = STATUS_CLOSED
    /\ meta_last_entry' = clients[cid].lastAddConfirmed
    /\ meta_version' = meta_version + 1
    /\ clients' = [clients EXCEPT ![cid] = [@ EXCEPT
          !.status = STATUS_CLOSED, !.metaVersion = meta_version + 1]]
    /\ UNCHANGED <<meta_fragments, b_entries, b_fenced, b_lac, messages>>

ClientClosesLedgerFail(cid) ==
    /\ clients[cid].status = STATUS_OPEN
    /\ clients[cid].metaVersion # meta_version
    /\ clients' = [clients EXCEPT ![cid].status = CLIENT_WITHDRAWN]
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                    b_entries, b_fenced, b_lac, messages>>

-----------------------------------------------------------------------------
(* Recovery actions *)

ClientStartsRecovery(cid) ==
    /\ clients[cid].status = Nil
    /\ meta_status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ meta_status' = STATUS_IN_RECOVERY
    /\ meta_version' = meta_version + 1
    /\ clients' = [clients EXCEPT ![cid] = [@ EXCEPT
          !.status = STATUS_IN_RECOVERY,
          !.metaVersion = meta_version + 1,
          !.metaFragments = meta_fragments,
          !.fenceAckers = {},
          !.fenceLacs = [b \in Bookies |-> 0],
          !.recEntry = 0, !.recPositive = {}, !.recNegative = {},
          !.recStatus = Unknown, !.recRequested = FALSE]]
    /\ messages' = messages \cup
         { [type |-> FenceRequestMessage, cid |-> cid, bookie |-> bk]
           : bk \in LastFragment(meta_fragments).ensemble }
    /\ UNCHANGED <<meta_fragments, meta_last_entry, b_entries, b_fenced, b_lac>>

ClientReceivesFencingReadLacResponse(cid) ==
    \E msg \in messages :
      /\ clients[cid].status = STATUS_IN_RECOVERY
      /\ msg.type = FenceResponseMessage
      /\ msg.cid = cid
      /\ msg.bookie \notin clients[cid].fenceAckers
      /\ clients' = [clients EXCEPT
            ![cid].fenceAckers = @ \cup {msg.bookie},
            ![cid].fenceLacs[msg.bookie] = msg.lac]
      /\ messages' = messages \ {msg}
      /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                      b_entries, b_fenced, b_lac>>

ClientSendsRecoveryReadRequests(cid) ==
    /\ clients[cid].status = STATUS_IN_RECOVERY
    /\ Cardinality(clients[cid].fenceAckers) >= WriteQuorum - AckQuorum + 1
    /\ ~clients[cid].recRequested
    /\ LET startEntry == IF clients[cid].recEntry = 0
                          THEN MaxSet({clients[cid].fenceLacs[bk] : bk \in clients[cid].fenceAckers}) + 1
                          ELSE clients[cid].recEntry
       IN /\ startEntry <= SendLimit + 1
          /\ clients' = [clients EXCEPT ![cid].recEntry = startEntry, ![cid].recRequested = TRUE]
          /\ messages' = messages \cup
               { [type |-> ReadRequestMessage, cid |-> cid, bookie |-> bk, entryId |-> startEntry]
                 : bk \in CurrentEnsemble(cid) }
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                    b_entries, b_fenced, b_lac>>

ClientReceivesRecoveryReadResponse(cid) ==
    \E msg \in messages :
      LET e == clients[cid].recEntry IN
      /\ clients[cid].status = STATUS_IN_RECOVERY
      /\ msg.type = ReadResponseMessage
      /\ msg.cid = cid
      /\ msg.entryId = e
      /\ msg.bookie \notin (clients[cid].recPositive \cup clients[cid].recNegative)
      /\ LET newPos == IF msg.result = OK THEN clients[cid].recPositive \cup {msg.bookie}
                        ELSE clients[cid].recPositive
             newNeg == IF msg.result = NoSuchEntry THEN clients[cid].recNegative \cup {msg.bookie}
                        ELSE clients[cid].recNegative
             newStatus == IF Cardinality(newPos) >= 1 THEN OK
                          ELSE IF Cardinality(newNeg) >= WriteQuorum - AckQuorum + 1 THEN NoSuchEntry
                          ELSE NeedMoreResponses
         IN clients' = [clients EXCEPT ![cid].recPositive = newPos,
                                        ![cid].recNegative = newNeg,
                                        ![cid].recStatus = newStatus]
      /\ messages' = messages \ {msg}
      /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                      b_entries, b_fenced, b_lac>>

ClientWritesBackEntry(cid) ==
    /\ clients[cid].status = STATUS_IN_RECOVERY
    /\ clients[cid].recStatus = OK
    /\ clients[cid].recEntry \in EntryIds
    /\ ~clients[cid].pendingAdds[clients[cid].recEntry].active
    /\ LET e == clients[cid].recEntry
           ens == CurrentEnsemble(cid)
       IN /\ clients' = [clients EXCEPT ![cid].pendingAdds[e] =
                [active |-> TRUE, confirmed |-> FALSE, isRecovery |-> TRUE,
                 ensemble |-> ens, ackers |-> {}, failedBookies |-> {}]]
          /\ messages' = messages \cup
               { [type |-> AddEntryRequestMessage, cid |-> cid, bookie |-> bk,
                  entryId |-> e, lac |-> e - 1, isRecovery |-> TRUE] : bk \in ens }
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                    b_entries, b_fenced, b_lac>>

RecoveryClientClosesLedger(cid) ==
    /\ clients[cid].status = STATUS_IN_RECOVERY
    /\ clients[cid].recStatus = NoSuchEntry
    /\ IF clients[cid].metaVersion = meta_version
       THEN /\ meta_status' = STATUS_CLOSED
            /\ meta_last_entry' = clients[cid].recEntry - 1
            /\ meta_version' = meta_version + 1
            /\ clients' = [clients EXCEPT ![cid].status = STATUS_CLOSED,
                                           ![cid].metaVersion = meta_version + 1]
       ELSE /\ meta_status' = meta_status
            /\ meta_last_entry' = meta_last_entry
            /\ meta_version' = meta_version
            /\ clients' = [clients EXCEPT ![cid].status = RECOVERY_ABORTED]
    /\ UNCHANGED <<meta_fragments, b_entries, b_fenced, b_lac, messages>>

-----------------------------------------------------------------------------
(* Bookie-side message processing *)

BookieReceivesAddEntryRequest(b) ==
    \E msg \in messages :
      /\ msg.type = AddEntryRequestMessage
      /\ msg.bookie = b
      /\ LET accept == msg.isRecovery \/ ~b_fenced[b] IN
         /\ messages' = (messages \ {msg}) \cup
              {[type |-> AddEntryResponseMessage, cid |-> msg.cid, bookie |-> b,
                entryId |-> msg.entryId,
                result |-> IF accept THEN OK ELSE FencedResult]}
         /\ IF accept
            THEN /\ b_entries' = [b_entries EXCEPT ![b] = @ \cup {msg.entryId}]
                 /\ b_lac' = [b_lac EXCEPT ![b] = IF msg.lac > @ THEN msg.lac ELSE @]
            ELSE UNCHANGED <<b_entries, b_lac>>
      /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                      b_fenced, clients>>

BookieReceivesFenceRequest(b) ==
    \E msg \in messages :
      /\ msg.type = FenceRequestMessage
      /\ msg.bookie = b
      /\ b_fenced' = [b_fenced EXCEPT ![b] = TRUE]
      /\ messages' = (messages \ {msg}) \cup
           {[type |-> FenceResponseMessage, cid |-> msg.cid, bookie |-> b, lac |-> b_lac[b]]}
      /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                      b_entries, b_lac, clients>>

BookieReceivesReadRequest(b) ==
    \E msg \in messages :
      /\ msg.type = ReadRequestMessage
      /\ msg.bookie = b
      /\ b_fenced' = [b_fenced EXCEPT ![b] = TRUE]
      /\ messages' = (messages \ {msg}) \cup
           {[type |-> ReadResponseMessage, cid |-> msg.cid, bookie |-> b,
             entryId |-> msg.entryId,
             result |-> IF msg.entryId \in b_entries[b] THEN OK ELSE NoSuchEntry]}
      /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                      b_entries, b_lac, clients>>

-----------------------------------------------------------------------------
(* Next-state relation and specification *)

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
    \/ \E b \in Bookies : BookieReceivesAddEntryRequest(b)
    \/ \E b \in Bookies : BookieReceivesFenceRequest(b)
    \/ \E b \in Bookies : BookieReceivesReadRequest(b)

Spec == Init /\ [][Next]_vars

-----------------------------------------------------------------------------
(* Properties *)

NoDivergenceBetweenClientAndMetaData ==
    \A c \in Clients :
        clients[c].metaVersion = meta_version => clients[c].metaFragments = meta_fragments

AllAckedEntriesAreReadable ==
    \A c \in Clients :
      LET ackedUpTo == IF clients[c].recEntry > 0
                        THEN clients[c].recEntry - 1
                        ELSE clients[c].lastAddConfirmed
      IN \A e \in 1..ackedUpTo :
           LET frag == FragmentForEntry(meta_fragments, e)
           IN Cardinality({bk \in frag.ensemble : e \in b_entries[bk]}) >= AckQuorum

Liveness == <>(\A c \in Clients : clients[c].status \notin {STATUS_OPEN, STATUS_IN_RECOVERY})

=============================================================================
