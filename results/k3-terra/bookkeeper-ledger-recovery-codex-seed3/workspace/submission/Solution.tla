------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences, FiniteSets

\* This module models one ledger.  Entries are their own data values.

CONSTANTS Bookies, Clients, WriteQuorum, AckQuorum, SendLimit, InflightLimit,
          Nil, NoSuchEntry, Unknown, OK, NeedMoreResponses,
          STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED,
          CLIENT_WITHDRAWN, RECOVERY_ABORTED,
          AddEntryRequestMessage, AddEntryResponseMessage,
          FenceRequestMessage, FenceResponseMessage,
          ReadRequestMessage, ReadResponseMessage

VARIABLES meta_status, meta_fragments, meta_last_entry, meta_version,
          b_entries, b_fenced, b_lac, clients, messages

vars == <<meta_status, meta_fragments, meta_last_entry, meta_version,
          b_entries, b_fenced, b_lac, clients, messages>>

EntryIds == 1..SendLimit
LacIds == 0..SendLimit

MetaStatuses == {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED}
ClientStatuses == MetaStatuses \cup {CLIENT_WITHDRAWN, RECOVERY_ABORTED}

FencingPhase == "fencing"
ReadingPhase == "reading"
WaitingReadPhase == "waitingRead"
WriteBackPhase == "writeBack"
WaitingWritePhase == "waitingWrite"
ClosingPhase == "closing"
ClosedPhase == "closed"
Phases == {Nil, FencingPhase, ReadingPhase, WaitingReadPhase,
           WriteBackPhase, WaitingWritePhase, ClosingPhase, ClosedPhase}

AllEnsembles ==
    { ensemble \in SUBSET Bookies : Cardinality(ensemble) = WriteQuorum }

Fragment(first, ensemble) ==
    [first_entry_id |-> first, ensemble |-> ensemble]

FragmentType == [first_entry_id : EntryIds, ensemble : AllEnsembles]

Op(entry, fragment, ensemble, recovery, sent) ==
    [entry |-> entry,
     fragment |-> fragment,
     ensemble |-> ensemble,
     recovery |-> recovery,
     sent |-> sent]

OpType == [entry : EntryIds,
           fragment : Nat,
           ensemble : AllEnsembles,
           recovery : BOOLEAN,
           sent : BOOLEAN]

EmptyAcknowledgers == [entry \in EntryIds |-> {}]
UnknownLacs == [bookie \in Bookies |-> Unknown]
UnknownReadResponses == [bookie \in Bookies |-> Unknown]

EmptyClient ==
    [view_status |-> Nil,
     view_fragments |-> <<>>,
     view_last_entry |-> Nil,
     view_version |-> 0,
     status |-> Nil,
     recovery |-> FALSE,
     current_fragment |-> Nil,
     pending_adds |-> {},
     last_add_pushed |-> 0,
     last_add_confirmed |-> 0,
     acknowledgers |-> EmptyAcknowledgers,
     confirmed_fences |-> {},
     fence_lacs |-> UnknownLacs,
     recovery_entry |-> Nil,
     recovery_responses |-> UnknownReadResponses,
     recovery_value |-> Unknown,
     recovery_phase |-> Nil,
     change_pending |-> FALSE,
     failed_bookies |-> {},
     attempted_ensembles |-> {}]

ClientType ==
    [view_status : MetaStatuses,
     view_fragments : Seq(FragmentType),
     view_last_entry : LacIds \cup {Nil},
     view_version : Nat,
     status : ClientStatuses,
     recovery : BOOLEAN,
     current_fragment : Nat \cup {Nil},
     pending_adds : SUBSET OpType,
     last_add_pushed : LacIds,
     last_add_confirmed : LacIds,
     acknowledgers : [EntryIds -> SUBSET Bookies],
     confirmed_fences : SUBSET Bookies,
     fence_lacs : [Bookies -> (LacIds \cup {Unknown})],
     recovery_entry : (0..(SendLimit + 1)) \cup {Nil},
     recovery_responses :
         [Bookies -> (EntryIds \cup {Unknown, NoSuchEntry})],
     recovery_value : EntryIds \cup {Nil, NoSuchEntry, Unknown},
     recovery_phase : Phases,
     change_pending : BOOLEAN,
     failed_bookies : SUBSET Bookies,
     attempted_ensembles : SUBSET AllEnsembles]

MessageKinds == {AddEntryRequestMessage, AddEntryResponseMessage,
                 FenceRequestMessage, FenceResponseMessage,
                 ReadRequestMessage, ReadResponseMessage}

MessageType ==
    [kind : MessageKinds,
     cid : Clients,
     bookie : Bookies,
     entry : EntryIds \cup {Nil},
     ensemble : SUBSET Bookies,
     lac : LacIds,
     success : {TRUE, FALSE, Unknown},
     value : LacIds \cup EntryIds \cup
             {Nil, NoSuchEntry, Unknown, OK, NeedMoreResponses},
     recovery : BOOLEAN,
     fragment : Nat \cup {Nil}]

Message(kind, cid, bookie, entry, ensemble, lac, success, value,
        recovery, fragment) ==
    [kind |-> kind,
     cid |-> cid,
     bookie |-> bookie,
     entry |-> entry,
     ensemble |-> ensemble,
     lac |-> lac,
     success |-> success,
     value |-> value,
     recovery |-> recovery,
     fragment |-> fragment]

AddRequest(c, op, bookie) ==
    Message(AddEntryRequestMessage, c, bookie, op.entry, op.ensemble,
            clients[c].last_add_confirmed, Unknown, Unknown, op.recovery,
            op.fragment)

AddRequests(c, op) ==
    {AddRequest(c, op, bookie) : bookie \in op.ensemble}

AddResponse(request, success) ==
    Message(AddEntryResponseMessage, request.cid, request.bookie,
            request.entry, request.ensemble, request.lac, success,
            IF success THEN OK ELSE Unknown, request.recovery,
            request.fragment)

FenceRequest(c, bookie, ensemble, fragment) ==
    Message(FenceRequestMessage, c, bookie, Nil, ensemble, 0, Unknown,
            Unknown, TRUE, fragment)

FenceResponse(request, lac) ==
    Message(FenceResponseMessage, request.cid, request.bookie, Nil,
            request.ensemble, lac, TRUE, lac, TRUE, request.fragment)

ReadRequest(c, entry, bookie, ensemble, fragment) ==
    Message(ReadRequestMessage, c, bookie, entry, ensemble, 0, Unknown,
            Unknown, TRUE, fragment)

ReadRequests(c, entry, ensemble, fragment) ==
    {ReadRequest(c, entry, bookie, ensemble, fragment) : bookie \in ensemble}

ReadResponse(request, exists) ==
    Message(ReadResponseMessage, request.cid, request.bookie, request.entry,
            request.ensemble, request.lac, exists,
            IF exists THEN request.entry ELSE NoSuchEntry, TRUE,
            request.fragment)

ReadCoverage == WriteQuorum - AckQuorum + 1

MaxNat(numbers) ==
    CHOOSE largest \in numbers : \A number \in numbers : number <= largest

Max2(left, right) == IF left >= right THEN left ELSE right

ContiguousLac(acknowledgers) ==
    MaxNat({lac \in LacIds :
              \A entry \in 1..lac :
                  Cardinality(acknowledgers[entry]) >= AckQuorum})

FragmentIndexForEntry(entry, fragments) ==
    MaxNat({index \in 1..Len(fragments) :
              fragments[index].first_entry_id <= entry})

PrefixWithoutLast(fragments) ==
    IF Len(fragments) = 1 THEN <<>>
    ELSE SubSeq(fragments, 1, Len(fragments) - 1)

InstallFragment(fragments, first, ensemble) ==
    IF Len(fragments) > 0 /\
       fragments[Len(fragments)].first_entry_id = first
    THEN Append(PrefixWithoutLast(fragments), Fragment(first, ensemble))
    ELSE Append(fragments, Fragment(first, ensemble))

RewritePending(pending, fragment, ensemble) ==
    {Op(op.entry, fragment, ensemble, op.recovery, FALSE) : op \in pending}

ResetAcknowledgers(acknowledgers, pending) ==
    [entry \in EntryIds |->
        IF (\E op \in pending : op.entry = entry)
        THEN {}
        ELSE acknowledgers[entry]]

MarkSent(op) ==
    Op(op.entry, op.fragment, op.ensemble, op.recovery, TRUE)

FreshEnsembles(c) ==
    {ensemble \in AllEnsembles :
        /\ ensemble \notin c.attempted_ensembles
        /\ ensemble \cap c.failed_bookies = {}}

MaxFenceLac(fences, lacs) ==
    MaxNat({0} \cup {lacs[bookie] : bookie \in fences})

RecoveryReadDecision(responses, ensemble) ==
    IF \E bookie \in ensemble : responses[bookie] \in EntryIds
    THEN OK
    ELSE IF Cardinality({bookie \in ensemble :
                         responses[bookie] = NoSuchEntry}) >= ReadCoverage
         THEN NoSuchEntry
         ELSE NeedMoreResponses

OrderedFragments(fragments) ==
    /\ fragments \in Seq(FragmentType)
    /\ (Len(fragments) = 0 \/ fragments[1].first_entry_id = 1)
    /\ \A index \in 1..(Len(fragments) - 1) :
           fragments[index].first_entry_id <
               fragments[index + 1].first_entry_id

ReadableFromEnsemble(entry, ensemble) ==
    Cardinality({bookie \in ensemble : entry \in b_entries[bookie]}) >= AckQuorum

EntryIsReadable(entry) ==
    /\ entry \in EntryIds
    /\ Len(meta_fragments) > 0
    /\ LET index == FragmentIndexForEntry(entry, meta_fragments) IN
       ReadableFromEnsemble(entry, meta_fragments[index].ensemble)

AckedByApplication(c, entry) == entry \in 1..c.last_add_confirmed

TypeOK ==
    /\ Bookies # {}
    /\ Clients # {}
    /\ WriteQuorum \in 1..Cardinality(Bookies)
    /\ AckQuorum \in 1..WriteQuorum
    /\ SendLimit \in Nat
    /\ InflightLimit \in Nat
    /\ meta_status \in MetaStatuses
    /\ OrderedFragments(meta_fragments)
    /\ meta_last_entry \in LacIds \cup {Nil}
    /\ meta_version \in Nat
    /\ meta_status = Nil =>
        /\ meta_fragments = <<>>
        /\ meta_last_entry = Nil
        /\ meta_version = 0
    /\ meta_status \in {STATUS_OPEN, STATUS_IN_RECOVERY} =>
        /\ Len(meta_fragments) > 0
        /\ meta_last_entry = Nil
        /\ meta_version >= 1
    /\ meta_status = STATUS_CLOSED =>
        /\ Len(meta_fragments) > 0
        /\ meta_last_entry \in LacIds
        /\ meta_version >= 1
    /\ b_entries \in [Bookies -> SUBSET EntryIds]
    /\ b_fenced \in [Bookies -> BOOLEAN]
    /\ b_lac \in [Bookies -> LacIds]
    /\ clients \in [Clients -> ClientType]
    /\ \A cid \in Clients : OrderedFragments(clients[cid].view_fragments)
    /\ messages \subseteq MessageType

NoDivergenceBetweenClientAndMetaData ==
    \A cid \in Clients :
        clients[cid].view_version = meta_version =>
            /\ clients[cid].view_status = meta_status
            /\ clients[cid].view_fragments = meta_fragments
            /\ clients[cid].view_last_entry = meta_last_entry

AllAckedEntriesAreReadable ==
    \A cid \in Clients :
        \A entry \in EntryIds :
            AckedByApplication(clients[cid], entry) => EntryIsReadable(entry)

O38 ==
    /\ TypeOK
    /\ NoDivergenceBetweenClientAndMetaData
    /\ AllAckedEntriesAreReadable

Init ==
    /\ meta_status = Nil
    /\ meta_fragments = <<>>
    /\ meta_last_entry = Nil
    /\ meta_version = 0
    /\ b_entries = [bookie \in Bookies |-> {}]
    /\ b_fenced = [bookie \in Bookies |-> FALSE]
    /\ b_lac = [bookie \in Bookies |-> 0]
    /\ clients = [cid \in Clients |-> EmptyClient]
    /\ messages = {}

ClientCreatesLedger(cid) ==
    /\ cid \in Clients
    /\ meta_status = Nil
    /\ meta_fragments = <<>>
    /\ meta_last_entry = Nil
    /\ \E ensemble \in AllEnsembles :
        /\ meta_status' = STATUS_OPEN
        /\ meta_fragments' = <<Fragment(1, ensemble)>>
        /\ meta_last_entry' = Nil
        /\ meta_version' = meta_version + 1
        /\ clients' =
            [clients EXCEPT ![cid] =
                [clients[cid] EXCEPT
                    !.view_status = STATUS_OPEN,
                    !.view_fragments = <<Fragment(1, ensemble)>>,
                    !.view_last_entry = Nil,
                    !.view_version = meta_version + 1,
                    !.status = STATUS_OPEN,
                    !.recovery = FALSE,
                    !.current_fragment = 1,
                    !.attempted_ensembles = {ensemble}]]
        /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>

ClientSendsAddEntryRequests(cid) ==
    LET c == clients[cid] IN
    /\ cid \in Clients
    /\ c.status = STATUS_OPEN
    /\ ~c.recovery
    /\ c.view_version = meta_version
    /\ c.view_status = STATUS_OPEN
    /\ meta_status = STATUS_OPEN
    /\ c.current_fragment \in 1..Len(c.view_fragments)
    /\ c.last_add_pushed < SendLimit
    /\ Cardinality(c.pending_adds) < InflightLimit
    /\ ~c.change_pending
    /\ \E entry \in EntryIds :
        /\ entry = c.last_add_pushed + 1
        /\ LET fragment == c.current_fragment IN
           LET ensemble == c.view_fragments[fragment].ensemble IN
           LET op == Op(entry, fragment, ensemble, FALSE, TRUE) IN
               /\ clients' =
                   [clients EXCEPT ![cid] =
                       [c EXCEPT
                           !.pending_adds = c.pending_adds \cup {op},
                           !.last_add_pushed = entry]]
               /\ messages' = messages \cup AddRequests(cid, op)
               /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                               meta_version, b_entries, b_fenced, b_lac>>

BookieAcceptsAddRequest(msg) ==
    /\ msg \in messages
    /\ msg.kind = AddEntryRequestMessage
    /\ msg.entry \in EntryIds
    /\ msg.bookie \in msg.ensemble
    /\ (~b_fenced[msg.bookie] \/ msg.recovery)
    /\ b_entries' =
        [b_entries EXCEPT ![msg.bookie] = @ \cup {msg.entry}]
    /\ b_fenced' = b_fenced
    /\ b_lac' =
        [b_lac EXCEPT ![msg.bookie] = Max2(@, msg.lac)]
    /\ messages' = (messages \ {msg}) \cup {AddResponse(msg, TRUE)}
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, clients>>

BookieRejectsAddRequest(msg) ==
    /\ msg \in messages
    /\ msg.kind = AddEntryRequestMessage
    /\ msg.bookie \in msg.ensemble
    /\ b_entries' = b_entries
    /\ b_fenced' = b_fenced
    /\ b_lac' = b_lac
    /\ messages' = (messages \ {msg}) \cup {AddResponse(msg, FALSE)}
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, clients>>

BookieProcessesFenceRequest(msg) ==
    /\ msg \in messages
    /\ msg.kind = FenceRequestMessage
    /\ msg.bookie \in msg.ensemble
    /\ b_entries' = b_entries
    /\ b_fenced' = [b_fenced EXCEPT ![msg.bookie] = TRUE]
    /\ b_lac' = b_lac
    /\ messages' =
        (messages \ {msg}) \cup {FenceResponse(msg, b_lac[msg.bookie])}
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, clients>>

BookieProcessesReadRequest(msg) ==
    /\ msg \in messages
    /\ msg.kind = ReadRequestMessage
    /\ msg.entry \in EntryIds
    /\ msg.bookie \in msg.ensemble
    /\ b_entries' = b_entries
    /\ b_fenced' = [b_fenced EXCEPT ![msg.bookie] = TRUE]
    /\ b_lac' = b_lac
    /\ messages' =
        (messages \ {msg}) \cup
            {ReadResponse(msg, msg.entry \in b_entries[msg.bookie])}
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, clients>>

ClientReceivesAddConfirmedResponse(cid) ==
    LET c == clients[cid] IN
    /\ cid \in Clients
    /\ c.status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ c.view_version = meta_version
    /\ c.view_status = meta_status
    /\ \E op \in c.pending_adds :
        \E msg \in messages :
            /\ msg.kind = AddEntryResponseMessage
            /\ msg.cid = cid
            /\ msg.success = TRUE
            /\ msg.entry = op.entry
            /\ msg.fragment = op.fragment
            /\ msg.ensemble = op.ensemble
            /\ msg.bookie \in op.ensemble
            /\ msg.bookie \notin c.acknowledgers[op.entry]
            /\ LET newAcknowledgers ==
                   [c.acknowledgers EXCEPT
                       ![op.entry] = c.acknowledgers[op.entry] \cup
                           {msg.bookie}]
               IN
               LET done ==
                   Cardinality(newAcknowledgers[op.entry]) >= AckQuorum
               IN
               LET newLac ==
                   IF op.recovery /\ done THEN op.entry
                   ELSE IF ~op.recovery THEN ContiguousLac(newAcknowledgers)
                   ELSE c.last_add_confirmed
               IN
               LET newPending ==
                   {pendingOp \in c.pending_adds :
                       pendingOp.entry > newLac}
               IN
                   /\ clients' =
                       [clients EXCEPT ![cid] =
                           [c EXCEPT
                               !.acknowledgers = newAcknowledgers,
                               !.pending_adds = newPending,
                               !.last_add_confirmed = newLac,
                               !.recovery_phase =
                                   IF op.recovery /\ done
                                   THEN IF op.entry = SendLimit
                                        THEN ClosingPhase
                                        ELSE ReadingPhase
                                   ELSE c.recovery_phase,
                               !.recovery_entry =
                                   IF op.recovery /\ done
                                   THEN op.entry + 1
                                   ELSE c.recovery_entry,
                               !.recovery_value =
                                   IF op.recovery /\ done
                                   THEN NoSuchEntry
                                   ELSE c.recovery_value]]
                   /\ messages' = messages \ {msg}
                   /\ UNCHANGED <<meta_status, meta_fragments,
                                   meta_last_entry, meta_version, b_entries,
                                   b_fenced, b_lac>>

ClientReceivesAddFencedResponse(cid) ==
    LET c == clients[cid] IN
    /\ cid \in Clients
    /\ c.status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ c.view_version = meta_version
    /\ c.view_status = meta_status
    /\ ~c.change_pending
    /\ \E op \in c.pending_adds :
        \E msg \in messages :
            /\ msg.kind = AddEntryResponseMessage
            /\ msg.cid = cid
            /\ msg.success = FALSE
            /\ msg.entry = op.entry
            /\ msg.fragment = op.fragment
            /\ msg.ensemble = op.ensemble
            /\ msg.bookie \in op.ensemble
            /\ clients' =
                [clients EXCEPT ![cid] =
                    [c EXCEPT
                        !.change_pending = TRUE,
                        !.failed_bookies = c.failed_bookies \cup {msg.bookie}]]
            /\ messages' = messages \ {msg}
            /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                            meta_version, b_entries, b_fenced, b_lac>>

ClientChangesEnsemble(cid) ==
    LET c == clients[cid] IN
    /\ cid \in Clients
    /\ c.status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ c.view_version = meta_version
    /\ c.view_status = meta_status
    /\ c.change_pending
    /\ c.pending_adds # {}
    /\ c.current_fragment = Len(meta_fragments)
    /\ c.last_add_confirmed < SendLimit
    /\ \E ensemble \in FreshEnsembles(c) :
        LET first == c.last_add_confirmed + 1 IN
        LET newFragments == InstallFragment(meta_fragments, first, ensemble) IN
        LET newFragment == Len(newFragments) IN
        LET newPending == RewritePending(c.pending_adds, newFragment, ensemble) IN
        LET newAcknowledgers ==
            ResetAcknowledgers(c.acknowledgers, newPending)
        IN
            /\ meta_status' = meta_status
            /\ meta_fragments' = newFragments
            /\ meta_last_entry' = meta_last_entry
            /\ meta_version' = meta_version + 1
            /\ clients' =
                [clients EXCEPT ![cid] =
                    [c EXCEPT
                        !.view_status = meta_status,
                        !.view_fragments = newFragments,
                        !.view_last_entry = meta_last_entry,
                        !.view_version = meta_version + 1,
                        !.current_fragment = newFragment,
                        !.pending_adds = newPending,
                        !.acknowledgers = newAcknowledgers,
                        !.change_pending = FALSE,
                        !.attempted_ensembles =
                            c.attempted_ensembles \cup {ensemble}]]
            /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>

ClientResendsPendingAddOp(cid) ==
    LET c == clients[cid] IN
    /\ cid \in Clients
    /\ c.status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ c.view_version = meta_version
    /\ c.view_status = meta_status
    /\ ~c.change_pending
    /\ \E op \in c.pending_adds :
        /\ ~op.sent
        /\ LET sentOp == MarkSent(op) IN
           /\ clients' =
               [clients EXCEPT ![cid] =
                   [c EXCEPT
                       !.pending_adds =
                           (c.pending_adds \ {op}) \cup {sentOp}]]
           /\ messages' = messages \cup AddRequests(cid, sentOp)
           /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                           meta_version, b_entries, b_fenced, b_lac>>

ClientClosesLedgerSuccess(cid) ==
    LET c == clients[cid] IN
    /\ cid \in Clients
    /\ c.status = STATUS_OPEN
    /\ ~c.recovery
    /\ c.view_version = meta_version
    /\ c.view_status = STATUS_OPEN
    /\ meta_status = STATUS_OPEN
    /\ c.pending_adds = {}
    /\ c.last_add_pushed = c.last_add_confirmed
    /\ meta_status' = STATUS_CLOSED
    /\ meta_fragments' = meta_fragments
    /\ meta_last_entry' = c.last_add_confirmed
    /\ meta_version' = meta_version + 1
    /\ clients' =
        [clients EXCEPT ![cid] =
            [c EXCEPT
                !.view_status = STATUS_CLOSED,
                !.view_fragments = meta_fragments,
                !.view_last_entry = c.last_add_confirmed,
                !.view_version = meta_version + 1,
                !.status = STATUS_CLOSED,
                !.recovery_phase = ClosedPhase]]
    /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>

ClientClosesLedgerFail(cid) ==
    LET c == clients[cid] IN
    /\ cid \in Clients
    /\ c.status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ (c.view_version # meta_version
        \/ c.view_status # meta_status
        \/ (c.change_pending /\ FreshEnsembles(c) = {}))
    /\ clients' =
        [clients EXCEPT ![cid] =
            [c EXCEPT
                !.status =
                    IF c.recovery THEN RECOVERY_ABORTED ELSE CLIENT_WITHDRAWN,
                !.pending_adds = {},
                !.change_pending = FALSE,
                !.recovery_phase = ClosedPhase]]
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, b_entries, b_fenced, b_lac, messages>>

ClientStartsRecovery(cid) ==
    LET c == clients[cid] IN
    /\ cid \in Clients
    /\ c.status = Nil
    /\ meta_status = STATUS_OPEN
    /\ Len(meta_fragments) > 0
    /\ LET fragment == Len(meta_fragments) IN
       LET ensemble == meta_fragments[fragment].ensemble IN
           /\ meta_status' = STATUS_IN_RECOVERY
           /\ meta_fragments' = meta_fragments
           /\ meta_last_entry' = meta_last_entry
           /\ meta_version' = meta_version + 1
           /\ clients' =
               [clients EXCEPT ![cid] =
                   [c EXCEPT
                       !.view_status = STATUS_IN_RECOVERY,
                       !.view_fragments = meta_fragments,
                       !.view_last_entry = meta_last_entry,
                       !.view_version = meta_version + 1,
                       !.status = STATUS_IN_RECOVERY,
                       !.recovery = TRUE,
                       !.current_fragment = fragment,
                       !.pending_adds = {},
                       !.last_add_pushed = 0,
                       !.last_add_confirmed = 0,
                       !.acknowledgers = EmptyAcknowledgers,
                       !.confirmed_fences = {},
                       !.fence_lacs = UnknownLacs,
                       !.recovery_entry = Nil,
                       !.recovery_responses = UnknownReadResponses,
                       !.recovery_value = Unknown,
                       !.recovery_phase = FencingPhase,
                       !.change_pending = FALSE,
                       !.failed_bookies = {},
                       !.attempted_ensembles = {ensemble}]]
           /\ messages' = messages \cup
               {FenceRequest(cid, bookie, ensemble, fragment) :
                    bookie \in ensemble}
           /\ UNCHANGED <<b_entries, b_fenced, b_lac>>

ClientReceivesFencingReadLacResponse(cid) ==
    LET c == clients[cid] IN
    /\ cid \in Clients
    /\ c.status = STATUS_IN_RECOVERY
    /\ c.recovery
    /\ c.view_version = meta_version
    /\ c.view_status = STATUS_IN_RECOVERY
    /\ c.recovery_phase = FencingPhase
    /\ \E msg \in messages :
        /\ msg.kind = FenceResponseMessage
        /\ msg.cid = cid
        /\ msg.success = TRUE
        /\ msg.bookie \notin c.confirmed_fences
        /\ msg.value \in LacIds
        /\ LET newFences == c.confirmed_fences \cup {msg.bookie} IN
           LET newLacs ==
               [c.fence_lacs EXCEPT ![msg.bookie] = msg.value]
           IN
           LET enough == Cardinality(newFences) >= ReadCoverage IN
           LET base == MaxFenceLac(newFences, newLacs) IN
           LET first ==
               c.view_fragments[c.current_fragment].first_entry_id IN
           LET recoveredLac == Max2(base, first - 1) IN
           LET nextEntry == recoveredLac + 1 IN
               /\ clients' =
                   [clients EXCEPT ![cid] =
                       [c EXCEPT
                           !.confirmed_fences = newFences,
                           !.fence_lacs = newLacs,
                           !.last_add_confirmed =
                               IF enough THEN recoveredLac
                               ELSE c.last_add_confirmed,
                           !.last_add_pushed =
                               IF enough THEN recoveredLac
                               ELSE c.last_add_pushed,
                           !.recovery_entry =
                               IF enough THEN nextEntry ELSE c.recovery_entry,
                           !.recovery_phase =
                               IF enough
                               THEN IF nextEntry <= SendLimit
                                    THEN ReadingPhase
                                    ELSE ClosingPhase
                               ELSE FencingPhase]]
               /\ messages' = messages \ {msg}
               /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                               meta_version, b_entries, b_fenced, b_lac>>

ClientSendsRecoveryReadRequests(cid) ==
    LET c == clients[cid] IN
    /\ cid \in Clients
    /\ c.status = STATUS_IN_RECOVERY
    /\ c.recovery
    /\ c.view_version = meta_version
    /\ c.view_status = STATUS_IN_RECOVERY
    /\ c.recovery_phase = ReadingPhase
    /\ c.recovery_entry \in EntryIds
    /\ LET fragment ==
           FragmentIndexForEntry(c.recovery_entry, c.view_fragments)
       IN
       LET ensemble == c.view_fragments[fragment].ensemble IN
           /\ clients' =
               [clients EXCEPT ![cid] =
                   [c EXCEPT
                       !.current_fragment = fragment,
                       !.recovery_responses = UnknownReadResponses,
                       !.recovery_phase = WaitingReadPhase]]
           /\ messages' = messages \cup
               ReadRequests(cid, c.recovery_entry, ensemble, fragment)
           /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                           meta_version, b_entries, b_fenced, b_lac>>

ClientReceivesRecoveryReadResponse(cid) ==
    LET c == clients[cid] IN
    /\ cid \in Clients
    /\ c.status = STATUS_IN_RECOVERY
    /\ c.recovery
    /\ c.view_version = meta_version
    /\ c.view_status = STATUS_IN_RECOVERY
    /\ c.recovery_phase = WaitingReadPhase
    /\ c.recovery_entry \in EntryIds
    /\ c.current_fragment \in 1..Len(c.view_fragments)
    /\ \E msg \in messages :
        /\ msg.kind = ReadResponseMessage
        /\ msg.cid = cid
        /\ msg.entry = c.recovery_entry
        /\ msg.fragment = c.current_fragment
        /\ msg.bookie \in c.view_fragments[c.current_fragment].ensemble
        /\ c.recovery_responses[msg.bookie] = Unknown
        /\ LET newResponses ==
               [c.recovery_responses EXCEPT ![msg.bookie] = msg.value]
           IN
           LET decision ==
               RecoveryReadDecision(newResponses,
                   c.view_fragments[c.current_fragment].ensemble)
           IN
               /\ clients' =
                   [clients EXCEPT ![cid] =
                       [c EXCEPT
                           !.recovery_responses = newResponses,
                           !.recovery_value =
                               IF decision = OK
                               THEN c.recovery_entry
                               ELSE IF decision = NoSuchEntry
                                    THEN NoSuchEntry
                                    ELSE c.recovery_value,
                           !.recovery_phase =
                               IF decision = OK THEN WriteBackPhase
                               ELSE IF decision = NoSuchEntry THEN ClosingPhase
                               ELSE WaitingReadPhase]]
               /\ messages' = messages \ {msg}
               /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                               meta_version, b_entries, b_fenced, b_lac>>

ClientWritesBackEntry(cid) ==
    LET c == clients[cid] IN
    /\ cid \in Clients
    /\ c.status = STATUS_IN_RECOVERY
    /\ c.recovery
    /\ c.view_version = meta_version
    /\ c.view_status = STATUS_IN_RECOVERY
    /\ c.recovery_phase = WriteBackPhase
    /\ c.recovery_entry \in EntryIds
    /\ c.current_fragment \in 1..Len(c.view_fragments)
    /\ c.pending_adds = {}
    /\ LET ensemble == c.view_fragments[c.current_fragment].ensemble IN
       LET op ==
           Op(c.recovery_entry, c.current_fragment, ensemble, TRUE, TRUE)
       IN
           /\ clients' =
               [clients EXCEPT ![cid] =
                   [c EXCEPT
                       !.pending_adds = {op},
                       !.acknowledgers =
                           [c.acknowledgers EXCEPT
                               ![c.recovery_entry] = {}],
                       !.recovery_phase = WaitingWritePhase,
                       !.attempted_ensembles =
                           c.attempted_ensembles \cup {ensemble}]]
           /\ messages' = messages \cup AddRequests(cid, op)
           /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                           meta_version, b_entries, b_fenced, b_lac>>

RecoveryClientClosesLedger(cid) ==
    LET c == clients[cid] IN
    /\ cid \in Clients
    /\ c.status = STATUS_IN_RECOVERY
    /\ c.recovery
    /\ c.recovery_phase = ClosingPhase
    /\ c.recovery_entry \in 1..(SendLimit + 1)
    /\ c.view_version = meta_version
    /\ c.view_status = STATUS_IN_RECOVERY
    /\ meta_status = STATUS_IN_RECOVERY
    /\ meta_status' = STATUS_CLOSED
    /\ meta_fragments' = meta_fragments
    /\ meta_last_entry' = c.recovery_entry - 1
    /\ meta_version' = meta_version + 1
    /\ clients' =
        [clients EXCEPT ![cid] =
            [c EXCEPT
                !.view_status = STATUS_CLOSED,
                !.view_fragments = meta_fragments,
                !.view_last_entry = c.recovery_entry - 1,
                !.view_version = meta_version + 1,
                !.status = STATUS_CLOSED,
                !.last_add_confirmed = c.recovery_entry - 1,
                !.last_add_pushed = c.recovery_entry - 1,
                !.recovery_phase = ClosedPhase]]
    /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>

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
    \/ \E msg \in messages : BookieAcceptsAddRequest(msg)
    \/ \E msg \in messages : BookieRejectsAddRequest(msg)
    \/ \E msg \in messages : BookieProcessesFenceRequest(msg)
    \/ \E msg \in messages : BookieProcessesReadRequest(msg)

Spec == Init /\ [][Next]_vars

Liveness ==
    <>[](\A cid \in Clients :
            clients[cid].status \notin {STATUS_OPEN, STATUS_IN_RECOVERY})

=============================================================================
