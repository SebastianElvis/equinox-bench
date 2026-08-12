---------------------------- MODULE Solution ----------------------------
(* A model of a single Apache BookKeeper ledger replicated over Bookies,  *)
(* written by possibly many Clients, plus a dedicated recovery protocol. *)
EXTENDS Naturals, FiniteSets, Sequences

CONSTANTS
  Bookies, Clients, WriteQuorum, AckQuorum, SendLimit, InflightLimit,
  Nil, NoSuchEntry, Unknown, OK, NeedMoreResponses,
  STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED, CLIENT_WITHDRAWN, RECOVERY_ABORTED,
  AddEntryRequestMessage, AddEntryResponseMessage,
  FenceRequestMessage, FenceResponseMessage,
  ReadRequestMessage, ReadResponseMessage

VARIABLES
  meta_status, meta_fragments, meta_last_entry, meta_version,
  b_entries, b_fenced, b_lac,
  clients, messages

vars == <<meta_status, meta_fragments, meta_last_entry, meta_version,
           b_entries, b_fenced, b_lac, clients, messages>>

----------------------------------------------------------------------------
(* Helper definitions *)

Entries == 1..SendLimit
ReadableEntries == 1..(SendLimit + 1)

EnsemblesOfSize(n) == {S \in SUBSET Bookies : Cardinality(S) = n}

MaxSet(S) == CHOOSE x \in S : \A y \in S : y <= x

QuorumReached(S, cohort_size) == Cardinality(S) >= cohort_size

FenceQuorumSize == WriteQuorum - AckQuorum + 1

RECURSIVE AdvanceLAC(_, _, _)
AdvanceLAC(ackersFn, cur, bound) ==
  IF /\ cur + 1 <= bound
     /\ Cardinality(ackersFn[cur + 1]) >= AckQuorum
  THEN AdvanceLAC(ackersFn, cur + 1, bound)
  ELSE cur

NewLastAddConfirmed(ackersFn, from) == AdvanceLAC(ackersFn, from, SendLimit)

RecoveryReadDecision(respStatus) ==
  IF Cardinality({b \in Bookies : respStatus[b] = OK}) >= 1
  THEN OK
  ELSE IF Cardinality({b \in Bookies : respStatus[b] = NoSuchEntry}) >= FenceQuorumSize
       THEN NoSuchEntry
       ELSE NeedMoreResponses

FragmentIndexForEntry(e, frags) ==
  MaxSet({i \in 1..Len(frags) : frags[i].first_entry <= e})

FragmentEnsembleForEntry(e, frags) == frags[FragmentIndexForEntry(e, frags)].ensemble

MetaStatuses == {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED}
ClientStatuses == {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED,
                    CLIENT_WITHDRAWN, RECOVERY_ABORTED}
RecPhases == {"none", "fencing", "reading", "writeback", "closing", "done"}

FragmentType == [first_entry: Nat, ensemble: SUBSET Bookies]
MetaViewType == [status: MetaStatuses, fragments: Seq(FragmentType),
                  last_entry: Nat \cup {NoSuchEntry}, version: Nat]

ClientType == [
  status: ClientStatuses,
  meta: MetaViewType,
  curr_fragment: Nat,
  last_add_pushed: Nat,
  last_add_confirmed: Nat,
  ackers: [Entries -> SUBSET Bookies],
  sent: [Entries -> SUBSET Bookies],
  bad_bookies: SUBSET Bookies,
  fence_lacs: [Bookies -> Nat \cup {Unknown}],
  confirmed_fences: SUBSET Bookies,
  rec_entry: Nat,
  rec_read_status: [Bookies -> {Unknown, OK, NoSuchEntry}],
  rec_requested: SUBSET Bookies,
  rec_phase: RecPhases
]

AddEntryRequestMsgs == [type: {AddEntryRequestMessage}, cid: Clients, bookie: Bookies,
                         entry: Entries, lac: 0..SendLimit, recovery: BOOLEAN]
AddEntryResponseMsgs == [type: {AddEntryResponseMessage}, cid: Clients, bookie: Bookies,
                          entry: Entries, recovery: BOOLEAN, status: {OK, "Fenced"}]
FenceRequestMsgs == [type: {FenceRequestMessage}, cid: Clients, bookie: Bookies]
FenceResponseMsgs == [type: {FenceResponseMessage}, cid: Clients, bookie: Bookies,
                       lac: 0..SendLimit]
ReadRequestMsgs == [type: {ReadRequestMessage}, cid: Clients, bookie: Bookies,
                     entry: ReadableEntries]
ReadResponseMsgs == [type: {ReadResponseMessage}, cid: Clients, bookie: Bookies,
                      entry: ReadableEntries, status: {OK, NoSuchEntry}]

MessageType ==
  AddEntryRequestMsgs \cup AddEntryResponseMsgs \cup
  FenceRequestMsgs \cup FenceResponseMsgs \cup
  ReadRequestMsgs \cup ReadResponseMsgs

----------------------------------------------------------------------------
(* Type correctness *)

TypeOK ==
  /\ meta_status \in MetaStatuses
  /\ meta_fragments \in Seq(FragmentType)
  /\ \A i \in 1..Len(meta_fragments) : Cardinality(meta_fragments[i].ensemble) = WriteQuorum
  /\ meta_last_entry \in Nat \cup {NoSuchEntry}
  /\ meta_version \in Nat
  /\ b_entries \in [Bookies -> SUBSET Entries]
  /\ b_fenced \in [Bookies -> BOOLEAN]
  /\ b_lac \in [Bookies -> Nat]
  /\ clients \in [Clients -> ClientType]
  /\ messages \subseteq MessageType

----------------------------------------------------------------------------
(* Initial state *)

InitClient == [
  status |-> Nil,
  meta |-> [status |-> Nil, fragments |-> <<>>, last_entry |-> NoSuchEntry, version |-> 0],
  curr_fragment |-> 0,
  last_add_pushed |-> 0,
  last_add_confirmed |-> 0,
  ackers |-> [e \in Entries |-> {}],
  sent |-> [e \in Entries |-> {}],
  bad_bookies |-> {},
  fence_lacs |-> [b \in Bookies |-> Unknown],
  confirmed_fences |-> {},
  rec_entry |-> 0,
  rec_read_status |-> [b \in Bookies |-> Unknown],
  rec_requested |-> {},
  rec_phase |-> "none"
]

Init ==
  /\ meta_status = Nil
  /\ meta_fragments = <<>>
  /\ meta_last_entry = NoSuchEntry
  /\ meta_version = 0
  /\ b_entries = [b \in Bookies |-> {}]
  /\ b_fenced = [b \in Bookies |-> FALSE]
  /\ b_lac = [b \in Bookies |-> 0]
  /\ clients = [c \in Clients |-> InitClient]
  /\ messages = {}

----------------------------------------------------------------------------
(* Client actions *)

ClientCreatesLedger(cid) ==
  /\ meta_status = Nil
  /\ clients[cid].status = Nil
  /\ \E ensemble \in EnsemblesOfSize(WriteQuorum) :
       LET frag == [first_entry |-> 1, ensemble |-> ensemble]
           frags == <<frag>>
       IN
       /\ meta_status' = STATUS_OPEN
       /\ meta_fragments' = frags
       /\ meta_last_entry' = NoSuchEntry
       /\ meta_version' = 1
       /\ clients' = [clients EXCEPT ![cid] =
             [@ EXCEPT !.status = STATUS_OPEN,
                       !.meta = [status |-> STATUS_OPEN, fragments |-> frags,
                                 last_entry |-> NoSuchEntry, version |-> 1],
                       !.curr_fragment = 1]]
  /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>

ClientSendsAddEntryRequests(cid) ==
  /\ clients[cid].status = STATUS_OPEN
  /\ LET c == clients[cid] IN
     /\ c.meta.version = meta_version
     /\ c.curr_fragment > 0
     /\ c.last_add_pushed < SendLimit
     /\ (c.last_add_pushed - c.last_add_confirmed) < InflightLimit
     /\ LET next == c.last_add_pushed + 1
            ens == c.meta.fragments[c.curr_fragment].ensemble
        IN
        /\ messages' = messages \cup
             {[type |-> AddEntryRequestMessage, cid |-> cid, bookie |-> b,
               entry |-> next, lac |-> c.last_add_confirmed, recovery |-> FALSE] : b \in ens}
        /\ clients' = [clients EXCEPT ![cid] =
              [c EXCEPT !.last_add_pushed = next,
                        !.sent = [c.sent EXCEPT ![next] = ens]]]
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac>>

ClientReceivesAddConfirmedResponse(cid) ==
  /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
  /\ \E msg \in messages :
       /\ msg.type = AddEntryResponseMessage
       /\ msg.cid = cid
       /\ msg.status = OK
       /\ msg.entry \in Entries
       /\ LET c == clients[cid]
              e == msg.entry
              bk == msg.bookie
              newAckers == [c.ackers EXCEPT ![e] = @ \cup {bk}]
              newLAC == NewLastAddConfirmed(newAckers, c.last_add_confirmed)
              recDone == /\ c.status = STATUS_IN_RECOVERY
                         /\ c.rec_phase = "writeback"
                         /\ c.rec_entry = e
                         /\ Cardinality(newAckers[e]) >= AckQuorum
          IN
          IF recDone
          THEN clients' = [clients EXCEPT ![cid] =
                 [c EXCEPT !.ackers = newAckers,
                           !.last_add_confirmed = newLAC,
                           !.rec_phase = "reading",
                           !.rec_entry = e + 1,
                           !.rec_read_status = [b \in Bookies |-> Unknown],
                           !.rec_requested = {}]]
          ELSE clients' = [clients EXCEPT ![cid] =
                 [c EXCEPT !.ackers = newAckers,
                           !.last_add_confirmed = newLAC]]
       /\ messages' = messages \ {msg}
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac>>

ClientReceivesAddFencedResponse(cid) ==
  /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
  /\ \E msg \in messages :
       /\ msg.type = AddEntryResponseMessage
       /\ msg.cid = cid
       /\ msg.status = "Fenced"
       /\ clients' = [clients EXCEPT ![cid] =
             [@ EXCEPT !.bad_bookies = @ \cup {msg.bookie}]]
       /\ messages' = messages \ {msg}
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac>>

ClientChangesEnsemble(cid) ==
  /\ \/ clients[cid].status = STATUS_OPEN
     \/ /\ clients[cid].status = STATUS_IN_RECOVERY
        /\ clients[cid].rec_phase = "writeback"
  /\ clients[cid].curr_fragment > 0
  /\ LET c == clients[cid]
         curEns == c.meta.fragments[c.curr_fragment].ensemble
     IN
     \E extra \in SUBSET curEns :
       LET bad == c.bad_bookies \cup extra IN
       /\ bad # {}
       /\ IF c.meta.version = meta_version
          THEN \E newEns \in EnsemblesOfSize(WriteQuorum) :
                 /\ newEns \cap bad = {}
                 /\ LET newFirst == c.last_add_confirmed + 1
                        newFragments == Append(meta_fragments, [first_entry |-> newFirst, ensemble |-> newEns])
                        newMeta == [status |-> meta_status, fragments |-> newFragments,
                                    last_entry |-> meta_last_entry, version |-> meta_version + 1]
                    IN
                    /\ meta_fragments' = newFragments
                    /\ meta_version' = meta_version + 1
                    /\ meta_status' = meta_status
                    /\ meta_last_entry' = meta_last_entry
                    /\ clients' = [clients EXCEPT ![cid] =
                          [c EXCEPT !.meta = newMeta,
                                    !.curr_fragment = Len(newFragments),
                                    !.bad_bookies = {},
                                    !.ackers = [e \in Entries |-> IF e >= newFirst THEN {} ELSE c.ackers[e]],
                                    !.sent = [e \in Entries |-> IF e >= newFirst THEN {} ELSE c.sent[e]]]]
                    /\ UNCHANGED messages
          ELSE /\ clients' = [clients EXCEPT ![cid] =
                     [c EXCEPT !.status = IF c.status = STATUS_OPEN THEN CLIENT_WITHDRAWN ELSE RECOVERY_ABORTED]]
               /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version, messages>>
  /\ UNCHANGED <<b_entries, b_fenced, b_lac>>

ClientResendsPendingAddOp(cid) ==
  /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
  /\ LET c == clients[cid] IN
     /\ c.meta.version = meta_version
     /\ c.curr_fragment > 0
     /\ LET frag == c.meta.fragments[c.curr_fragment]
            ens == frag.ensemble
        IN
        \E e \in Entries :
          /\ e <= c.last_add_pushed
          /\ e > c.last_add_confirmed
          /\ e >= frag.first_entry
          /\ (ens \ c.sent[e]) # {}
          /\ LET recov == c.status = STATUS_IN_RECOVERY
                 toSend == ens \ c.sent[e]
             IN
             /\ messages' = messages \cup
                  {[type |-> AddEntryRequestMessage, cid |-> cid, bookie |-> b,
                    entry |-> e, lac |-> c.last_add_confirmed, recovery |-> recov] : b \in toSend}
             /\ clients' = [clients EXCEPT ![cid] =
                   [c EXCEPT !.sent = [c.sent EXCEPT ![e] = c.sent[e] \cup toSend]]]
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac>>

ClientClosesLedgerSuccess(cid) ==
  /\ clients[cid].status = STATUS_OPEN
  /\ LET c == clients[cid] IN
     /\ c.meta.version = meta_version
     /\ c.last_add_confirmed = c.last_add_pushed
     /\ LET newMeta == [status |-> STATUS_CLOSED, fragments |-> meta_fragments,
                         last_entry |-> c.last_add_confirmed, version |-> meta_version + 1]
        IN
        /\ meta_status' = STATUS_CLOSED
        /\ meta_last_entry' = c.last_add_confirmed
        /\ meta_version' = meta_version + 1
        /\ meta_fragments' = meta_fragments
        /\ clients' = [clients EXCEPT ![cid] =
              [c EXCEPT !.status = STATUS_CLOSED, !.meta = newMeta]]
  /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>

ClientClosesLedgerFail(cid) ==
  /\ clients[cid].status = STATUS_OPEN
  /\ LET c == clients[cid] IN
     /\ c.last_add_confirmed = c.last_add_pushed
     /\ c.meta.version # meta_version
     /\ clients' = [clients EXCEPT ![cid] = [c EXCEPT !.status = CLIENT_WITHDRAWN]]
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac, messages>>

ClientStartsRecovery(cid) ==
  /\ meta_status = STATUS_OPEN
  /\ clients[cid].status = Nil
  /\ LET lastFrag == meta_fragments[Len(meta_fragments)]
         ens == lastFrag.ensemble
         newMeta == [status |-> STATUS_IN_RECOVERY, fragments |-> meta_fragments,
                     last_entry |-> meta_last_entry, version |-> meta_version + 1]
     IN
     /\ meta_status' = STATUS_IN_RECOVERY
     /\ meta_version' = meta_version + 1
     /\ meta_fragments' = meta_fragments
     /\ meta_last_entry' = meta_last_entry
     /\ clients' = [clients EXCEPT ![cid] =
           [@ EXCEPT !.status = STATUS_IN_RECOVERY,
                     !.meta = newMeta,
                     !.curr_fragment = Len(meta_fragments),
                     !.rec_phase = "fencing",
                     !.confirmed_fences = {},
                     !.fence_lacs = [b \in Bookies |-> Unknown]]]
     /\ messages' = messages \cup {[type |-> FenceRequestMessage, cid |-> cid, bookie |-> b] : b \in ens}
  /\ UNCHANGED <<b_entries, b_fenced, b_lac>>

ClientReceivesFencingReadLacResponse(cid) ==
  /\ clients[cid].status = STATUS_IN_RECOVERY
  /\ clients[cid].rec_phase = "fencing"
  /\ \E msg \in messages :
       /\ msg.type = FenceResponseMessage
       /\ msg.cid = cid
       /\ LET c == clients[cid]
              newFenceLacs == [c.fence_lacs EXCEPT ![msg.bookie] = msg.lac]
              newConfirmed == c.confirmed_fences \cup {msg.bookie}
          IN IF QuorumReached(newConfirmed, FenceQuorumSize)
             THEN LET candidateLAC == MaxSet({newFenceLacs[b] : b \in newConfirmed}) IN
                  clients' = [clients EXCEPT ![cid] =
                       [c EXCEPT !.fence_lacs = newFenceLacs,
                                 !.confirmed_fences = newConfirmed,
                                 !.rec_phase = "reading",
                                 !.rec_entry = candidateLAC + 1,
                                 !.last_add_confirmed = candidateLAC,
                                 !.rec_read_status = [b \in Bookies |-> Unknown],
                                 !.rec_requested = {}]]
             ELSE clients' = [clients EXCEPT ![cid] =
                       [c EXCEPT !.fence_lacs = newFenceLacs,
                                 !.confirmed_fences = newConfirmed]]
       /\ messages' = messages \ {msg}
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac>>

ClientSendsRecoveryReadRequests(cid) ==
  /\ clients[cid].status = STATUS_IN_RECOVERY
  /\ clients[cid].rec_phase = "reading"
  /\ LET c == clients[cid] IN
     /\ c.curr_fragment > 0
     /\ c.rec_entry \in ReadableEntries
     /\ LET ens == c.meta.fragments[c.curr_fragment].ensemble
            toSend == ens \ c.rec_requested
        IN
        /\ toSend # {}
        /\ messages' = messages \cup
             {[type |-> ReadRequestMessage, cid |-> cid, bookie |-> b, entry |-> c.rec_entry] : b \in toSend}
        /\ clients' = [clients EXCEPT ![cid] =
              [c EXCEPT !.rec_requested = c.rec_requested \cup toSend]]
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac>>

ClientReceivesRecoveryReadResponse(cid) ==
  /\ clients[cid].status = STATUS_IN_RECOVERY
  /\ clients[cid].rec_phase = "reading"
  /\ \E msg \in messages :
       /\ msg.type = ReadResponseMessage
       /\ msg.cid = cid
       /\ msg.entry = clients[cid].rec_entry
       /\ LET c == clients[cid]
              newStatus == [c.rec_read_status EXCEPT ![msg.bookie] = msg.status]
              decision == RecoveryReadDecision(newStatus)
              newPhase == CASE decision = OK -> "writeback"
                            [] decision = NoSuchEntry -> "closing"
                            [] OTHER -> "reading"
          IN clients' = [clients EXCEPT ![cid] =
                [c EXCEPT !.rec_read_status = newStatus, !.rec_phase = newPhase]]
       /\ messages' = messages \ {msg}
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac>>

ClientWritesBackEntry(cid) ==
  /\ clients[cid].status = STATUS_IN_RECOVERY
  /\ clients[cid].rec_phase = "writeback"
  /\ LET c == clients[cid] IN
     /\ c.curr_fragment > 0
     /\ c.rec_entry \in Entries
     /\ LET ens == c.meta.fragments[c.curr_fragment].ensemble
            e == c.rec_entry
            toSend == ens \ c.sent[e]
        IN
        /\ toSend # {}
        /\ messages' = messages \cup
             {[type |-> AddEntryRequestMessage, cid |-> cid, bookie |-> b,
               entry |-> e, lac |-> c.last_add_confirmed, recovery |-> TRUE] : b \in toSend}
        /\ clients' = [clients EXCEPT ![cid] =
              [c EXCEPT !.sent = [c.sent EXCEPT ![e] = c.sent[e] \cup toSend],
                        !.last_add_pushed = IF e > c.last_add_pushed THEN e ELSE c.last_add_pushed]]
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                 b_entries, b_fenced, b_lac>>

RecoveryClientClosesLedger(cid) ==
  /\ clients[cid].status = STATUS_IN_RECOVERY
  /\ clients[cid].rec_phase = "closing"
  /\ LET c == clients[cid]
         newLastEntry == c.rec_entry - 1
     IN
     IF c.meta.version = meta_version
     THEN LET newMeta == [status |-> STATUS_CLOSED, fragments |-> meta_fragments,
                           last_entry |-> newLastEntry, version |-> meta_version + 1]
          IN
          /\ meta_status' = STATUS_CLOSED
          /\ meta_last_entry' = newLastEntry
          /\ meta_version' = meta_version + 1
          /\ meta_fragments' = meta_fragments
          /\ clients' = [clients EXCEPT ![cid] =
                [c EXCEPT !.status = STATUS_CLOSED, !.meta = newMeta, !.rec_phase = "done"]]
     ELSE /\ clients' = [clients EXCEPT ![cid] = [c EXCEPT !.status = RECOVERY_ABORTED]]
          /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version>>
  /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>

----------------------------------------------------------------------------
(* Bookie actions *)

BookieProcessesAddRequest(bk) ==
  \E msg \in messages :
    /\ msg.type = AddEntryRequestMessage
    /\ msg.bookie = bk
    /\ LET success == ~b_fenced[bk]
           resp == [type |-> AddEntryResponseMessage, cid |-> msg.cid, bookie |-> bk,
                    entry |-> msg.entry, recovery |-> msg.recovery,
                    status |-> IF success THEN OK ELSE "Fenced"]
       IN
       /\ b_entries' = IF success THEN [b_entries EXCEPT ![bk] = @ \cup {msg.entry}] ELSE b_entries
       /\ b_lac' = IF success THEN [b_lac EXCEPT ![bk] = IF msg.lac > @ THEN msg.lac ELSE @] ELSE b_lac
       /\ messages' = (messages \ {msg}) \cup {resp}
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version, b_fenced, clients>>

BookieProcessesFenceRequest(bk) ==
  \E msg \in messages :
    /\ msg.type = FenceRequestMessage
    /\ msg.bookie = bk
    /\ LET resp == [type |-> FenceResponseMessage, cid |-> msg.cid, bookie |-> bk, lac |-> b_lac[bk]] IN
       /\ b_fenced' = [b_fenced EXCEPT ![bk] = TRUE]
       /\ messages' = (messages \ {msg}) \cup {resp}
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version, b_entries, b_lac, clients>>

BookieProcessesReadRequest(bk) ==
  \E msg \in messages :
    /\ msg.type = ReadRequestMessage
    /\ msg.bookie = bk
    /\ LET st == IF msg.entry \in b_entries[bk] THEN OK ELSE NoSuchEntry
           resp == [type |-> ReadResponseMessage, cid |-> msg.cid, bookie |-> bk,
                    entry |-> msg.entry, status |-> st]
       IN
       /\ b_fenced' = [b_fenced EXCEPT ![bk] = TRUE]
       /\ messages' = (messages \ {msg}) \cup {resp}
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version, b_entries, b_lac, clients>>

----------------------------------------------------------------------------
(* Next-state relation, specification *)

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
  \/ \E bk \in Bookies : BookieProcessesAddRequest(bk)
  \/ \E bk \in Bookies : BookieProcessesFenceRequest(bk)
  \/ \E bk \in Bookies : BookieProcessesReadRequest(bk)

Spec == Init /\ [][Next]_vars

----------------------------------------------------------------------------
(* Correctness properties *)

NoDivergenceBetweenClientAndMetaData ==
  \A cid \in Clients :
    clients[cid].meta.version = meta_version =>
      /\ clients[cid].meta.status = meta_status
      /\ clients[cid].meta.fragments = meta_fragments
      /\ clients[cid].meta.last_entry = meta_last_entry

AllAckedEntriesAreReadable ==
  \A cid \in Clients :
    \A e \in 1..clients[cid].last_add_confirmed :
      Cardinality({b \in FragmentEnsembleForEntry(e, meta_fragments) : e \in b_entries[b]}) >= AckQuorum

Liveness ==
  <>[] (\A cid \in Clients : clients[cid].status \notin {STATUS_OPEN, STATUS_IN_RECOVERY})

============================================================================
