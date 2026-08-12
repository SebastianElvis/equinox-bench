---------------- MODULE Solution ----------------
EXTENDS Naturals, FiniteSets, Sequences

CONSTANTS Bookies, Clients, WriteQuorum, AckQuorum, SendLimit, InflightLimit,
          AddEntryRequestMessage, AddEntryResponseMessage,
          FenceRequestMessage, FenceResponseMessage,
          ReadRequestMessage, ReadResponseMessage,
          Nil, NoSuchEntry, Unknown, OK, NeedMoreResponses,
          STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED,
          CLIENT_WITHDRAWN, RECOVERY_ABORTED

VARIABLES meta_status, meta_fragments, meta_last_entry, meta_version,
          b_entries, b_fenced, b_lac, clients, messages

vars == <<meta_status, meta_fragments, meta_last_entry, meta_version,
          b_entries, b_fenced, b_lac, clients, messages>>

\* Internal client phases.  The public status values remain in client records.
PhaseNone       == 0
PhaseFencing    == 1
PhaseReading    == 2
PhaseWriteback  == 3
PhaseReadyClose == 4
Phases == {PhaseNone, PhaseFencing, PhaseReading, PhaseWriteback,
           PhaseReadyClose}

MetaStatuses == {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED}
ClientStatuses == {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED,
                   CLIENT_WITHDRAWN, RECOVERY_ABORTED}
EntryIds == 1..SendLimit

\* At most one ensemble replacement starts at each bounded entry.  This keeps
\* the finite abstraction finite while preserving a replacement for each
\* possible pending entry.
MaxMetaVersion == SendLimit + 3

ValidEnsembles ==
  {ensemble \in SUBSET Bookies : Cardinality(ensemble) = WriteQuorum}

FenceCoverage == WriteQuorum - AckQuorum + 1

IsPermutation(permutation, values) ==
  /\ permutation \in [values -> values]
  /\ \A left \in values : \A right \in values :
       permutation[left] = permutation[right] => left = right

BookiePermutations ==
  {permutation \in [Bookies -> Bookies] :
     IsPermutation(permutation, Bookies)}

ClientPermutations ==
  {permutation \in [Clients -> Clients] :
     IsPermutation(permutation, Clients)}

\* TLC uses this set in Solution.cfg.  It only renames interchangeable roles.
Symmetry ==
  {[value \in (Bookies \cup Clients) |->
      IF value \in Bookies
      THEN bookie_permutation[value]
      ELSE client_permutation[value]] :
    bookie_permutation \in BookiePermutations,
    client_permutation \in ClientPermutations}

Fragment == [first : EntryIds, ensemble : ValidEnsembles, changed : BOOLEAN]

FragmentsOK(fragments) ==
  /\ fragments \in Seq(Fragment)
  /\ Len(fragments) <= SendLimit
  /\ \A i \in 1..(Len(fragments) - 1) :
       fragments[i].first < fragments[i + 1].first

MetadataOK ==
  /\ meta_status \in MetaStatuses
  /\ meta_fragments \in Seq(Fragment)
  /\ FragmentsOK(meta_fragments)
  /\ meta_last_entry \in ({Nil} \cup (0..SendLimit))
  /\ meta_version \in 0..MaxMetaVersion
  /\ (meta_status = Nil) <=>
       /\ meta_fragments = <<>>
       /\ meta_last_entry = Nil
       /\ meta_version = 0
  /\ meta_status # Nil =>
       /\ Len(meta_fragments) > 0
       /\ meta_last_entry \in 0..SendLimit
       /\ meta_version >= 1

EmptyAcks == [entry \in EntryIds |-> {}]
UnknownLacs == [bookie \in Bookies |-> Unknown]

InactiveClient(cid) ==
  [id               |-> cid,
   view_status      |-> Nil,
   view_fragments   |-> <<>>,
   view_last_entry  |-> Nil,
   version          |-> 0,
   status           |-> Nil,
   current_fragment |-> 0,
   pending          |-> {},
   last_pushed      |-> 0,
   last_confirmed   |-> 0,
   confirmed        |-> {},
   ackers           |-> EmptyAcks,
   fenced           |-> {},
   fence_lacs       |-> UnknownLacs,
   unavailable      |-> {},
   phase            |-> PhaseNone,
   recovery_entry   |-> 0,
   recovery_last    |-> 0,
   read_yes         |-> {},
   read_no          |-> {},
   needs_change     |-> FALSE]

ClientRecordType ==
  [id               : Clients,
   view_status      : MetaStatuses,
   view_fragments   : Seq(Fragment),
   view_last_entry  : ({Nil} \cup (0..SendLimit)),
   version          : 0..MaxMetaVersion,
   status           : ClientStatuses,
   current_fragment : 0..SendLimit,
   pending          : SUBSET EntryIds,
   last_pushed      : 0..SendLimit,
   last_confirmed   : 0..SendLimit,
   confirmed        : SUBSET EntryIds,
   ackers           : [EntryIds -> SUBSET Bookies],
   fenced           : SUBSET Bookies,
   fence_lacs       : [Bookies -> ({Unknown} \cup (0..SendLimit))],
   unavailable      : SUBSET Bookies,
   phase            : Phases,
   recovery_entry   : 0..(SendLimit + 1),
   recovery_last    : 0..SendLimit,
   read_yes         : SUBSET Bookies,
   read_no          : SUBSET Bookies,
   needs_change     : BOOLEAN]

ClientOK(c) ==
  /\ c \in ClientRecordType
  /\ FragmentsOK(c.view_fragments)
  /\ (Len(c.view_fragments) = 0 <=> c.current_fragment = 0)
  /\ Len(c.view_fragments) > 0 =>
       c.current_fragment \in 1..Len(c.view_fragments)
  /\ c.last_confirmed <= c.last_pushed
  /\ c.recovery_last <= SendLimit
  /\ c.pending \subseteq (c.last_confirmed + 1)..c.last_pushed
  /\ c.confirmed \subseteq EntryIds

AddRequestType ==
  [kind      : {AddEntryRequestMessage},
   client    : Clients,
   entry     : EntryIds,
   bookie    : Bookies,
   recovery  : BOOLEAN,
   fragment  : 1..SendLimit,
   version   : 0..MaxMetaVersion,
   lac       : 0..SendLimit]

AddResponseType ==
  [kind      : {AddEntryResponseMessage},
   client    : Clients,
   entry     : EntryIds,
   bookie    : Bookies,
   recovery  : BOOLEAN,
   fragment  : 1..SendLimit,
   version   : 0..MaxMetaVersion,
   success   : BOOLEAN]

FenceRequestType ==
  [kind      : {FenceRequestMessage},
   client    : Clients,
   bookie    : Bookies,
   fragment  : 1..SendLimit,
   version   : 0..MaxMetaVersion]

FenceResponseType ==
  [kind      : {FenceResponseMessage},
   client    : Clients,
   bookie    : Bookies,
   fragment  : 1..SendLimit,
   version   : 0..MaxMetaVersion,
   lac       : 0..SendLimit]

ReadRequestType ==
  [kind      : {ReadRequestMessage},
   client    : Clients,
   entry     : EntryIds,
   bookie    : Bookies,
   fragment  : 1..SendLimit,
   version   : 0..MaxMetaVersion]

ReadResponseType ==
  [kind      : {ReadResponseMessage},
   client    : Clients,
   entry     : EntryIds,
   bookie    : Bookies,
   fragment  : 1..SendLimit,
   version   : 0..MaxMetaVersion,
   value     : (EntryIds \cup {NoSuchEntry})]

MessageType == AddRequestType \cup AddResponseType \cup
               FenceRequestType \cup FenceResponseType \cup
               ReadRequestType \cup ReadResponseType

CurrentEnsemble(c) == c.view_fragments[c.current_fragment].ensemble

\* Maximum is defined here because the pinned standard modules do not export it.
Maximum(s) == CHOOSE n \in s : \A other \in s : other <= n

FragmentFor(entry, fragments) ==
  LET candidates == {i \in 1..Len(fragments) : fragments[i].first <= entry}
  IN fragments[Maximum(candidates)]

EnsembleFor(entry, fragments) == FragmentFor(entry, fragments).ensemble

ClientHasCurrentMetadata(c) ==
  /\ c.version = meta_version
  /\ c.view_status = meta_status
  /\ c.view_fragments = meta_fragments
  /\ c.view_last_entry = meta_last_entry

IsRecovery(c) == c.status = STATUS_IN_RECOVERY

GlobalAcknowledgedLac ==
  IF Clients = {} THEN 0 ELSE Maximum({clients[cid].last_confirmed : cid \in Clients})

AcknowledgedEntries ==
  {entry \in EntryIds : \E cid \in Clients : entry <= clients[cid].last_confirmed}

ContiguousLac(lac, confirmed, pushed) ==
  Maximum({n \in lac..pushed :
         \A entry \in (lac + 1)..n : entry \in confirmed})

ClearAcks(ackers, pending) ==
  [entry \in EntryIds |-> IF entry \in pending THEN {} ELSE ackers[entry]]

AddReq(c, entry, bookie, recovery) ==
  [kind     |-> AddEntryRequestMessage,
   client   |-> c.id,
   entry    |-> entry,
   bookie   |-> bookie,
   recovery |-> recovery,
   fragment |-> c.current_fragment,
   version  |-> c.version,
   lac      |-> c.last_confirmed]

AddResp(request, success) ==
  [kind     |-> AddEntryResponseMessage,
   client   |-> request.client,
   entry    |-> request.entry,
   bookie   |-> request.bookie,
   recovery |-> request.recovery,
   fragment |-> request.fragment,
   version  |-> request.version,
   success  |-> success]

FenceReq(c, bookie) ==
  [kind     |-> FenceRequestMessage,
   client   |-> c.id,
   bookie   |-> bookie,
   fragment |-> c.current_fragment,
   version  |-> c.version]

FenceResp(request, lac) ==
  [kind     |-> FenceResponseMessage,
   client   |-> request.client,
   bookie   |-> request.bookie,
   fragment |-> request.fragment,
   version  |-> request.version,
   lac      |-> lac]

ReadReq(c, entry, bookie) ==
  [kind     |-> ReadRequestMessage,
   client   |-> c.id,
   entry    |-> entry,
   bookie   |-> bookie,
   fragment |-> c.current_fragment,
   version  |-> c.version]

ReadResp(request, value) ==
  [kind     |-> ReadResponseMessage,
   client   |-> request.client,
   entry    |-> request.entry,
   bookie   |-> request.bookie,
   fragment |-> request.fragment,
   version  |-> request.version,
   value    |-> value]

HasAddTraffic(c, entry) ==
  \E message \in messages :
    /\ message.kind \in {AddEntryRequestMessage, AddEntryResponseMessage}
    /\ message.client = c.id
    /\ message.entry = entry
    /\ message.recovery = IsRecovery(c)
    /\ message.fragment = c.current_fragment
    /\ message.version = c.version

HasReadTraffic(c) ==
  \E message \in messages :
    /\ message.kind \in {ReadRequestMessage, ReadResponseMessage}
    /\ message.client = c.id
    /\ message.entry = c.recovery_entry
    /\ message.fragment = c.current_fragment
    /\ message.version = c.version

CanChangeAt(fragments, first_entry) ==
  /\ first_entry \in EntryIds
  /\ Len(fragments) > 0
  /\ fragments[Len(fragments)].first <= first_entry
  /\ IF fragments[Len(fragments)].first = first_entry
        THEN ~fragments[Len(fragments)].changed
        ELSE Len(fragments) < SendLimit

ChangedFragments(fragments, first_entry, ensemble) ==
  IF fragments[Len(fragments)].first = first_entry
  THEN [fragments EXCEPT
          ![Len(fragments)] = [@ EXCEPT !.ensemble = ensemble,
                                          !.changed = TRUE]]
  ELSE Append(fragments,
              [first |-> first_entry, ensemble |-> ensemble, changed |-> TRUE])

RecoveryStart(c) ==
  [c EXCEPT
    !.view_status = STATUS_IN_RECOVERY,
    !.view_fragments = meta_fragments,
    !.view_last_entry = meta_last_entry,
    !.version = meta_version + 1,
    !.status = STATUS_IN_RECOVERY,
    !.current_fragment = Len(meta_fragments),
    !.pending = {},
    !.last_pushed = c.last_confirmed,
    !.confirmed = {entry \in EntryIds : entry <= c.last_confirmed},
    !.fenced = {},
    !.fence_lacs = UnknownLacs,
    !.phase = PhaseFencing,
    !.recovery_entry = 0,
    !.recovery_last = c.last_confirmed,
    !.read_yes = {},
    !.read_no = {},
    !.needs_change = FALSE]

Init ==
  /\ meta_status = Nil
  /\ meta_fragments = <<>>
  /\ meta_last_entry = Nil
  /\ meta_version = 0
  /\ b_entries = [bookie \in Bookies |-> {}]
  /\ b_fenced = [bookie \in Bookies |-> FALSE]
  /\ b_lac = [bookie \in Bookies |-> 0]
  /\ clients = [cid \in Clients |-> InactiveClient(cid)]
  /\ messages = {}

ClientCreatesLedger(cid) ==
  /\ meta_status = Nil
  /\ clients[cid].status = Nil
  /\ meta_version < MaxMetaVersion
  /\ \E ensemble \in ValidEnsembles :
       LET c == [InactiveClient(cid) EXCEPT
                    !.view_status = STATUS_OPEN,
                    !.view_fragments =
                        <<[first |-> 1, ensemble |-> ensemble, changed |-> FALSE]>>,
                    !.view_last_entry = 0,
                    !.version = 1,
                    !.status = STATUS_OPEN,
                    !.current_fragment = 1]
       IN /\ meta_status' = STATUS_OPEN
          /\ meta_fragments' = c.view_fragments
          /\ meta_last_entry' = 0
          /\ meta_version' = 1
          /\ clients' = [clients EXCEPT ![cid] = c]
          /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>

ClientSendsAddEntryRequests(cid) ==
  LET c == clients[cid] IN
  /\ c.status = STATUS_OPEN
  /\ ClientHasCurrentMetadata(c)
  /\ meta_status = STATUS_OPEN
  /\ c.current_fragment = Len(c.view_fragments)
  /\ c.last_pushed < SendLimit
  /\ c.last_pushed - c.last_confirmed < InflightLimit
  /\ ~c.needs_change
  /\ LET entry == c.last_pushed + 1 IN
     /\ clients' = [clients EXCEPT ![cid] =
           [c EXCEPT !.pending = c.pending \cup {entry},
                     !.last_pushed = entry,
                     !.ackers = [c.ackers EXCEPT ![entry] = {}]]]
     /\ messages' = messages \cup
           {AddReq(c, entry, bookie, FALSE) : bookie \in CurrentEnsemble(c)}
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                b_entries, b_fenced, b_lac>>

BookieProcessesAddRequest(request) ==
  /\ request \in messages
  /\ request.kind = AddEntryRequestMessage
  /\ \E success \in BOOLEAN :
       /\ success => (~b_fenced[request.bookie] \/ request.recovery)
       /\ b_entries' =
            IF success
            THEN [b_entries EXCEPT ![request.bookie] = @ \cup {request.entry}]
            ELSE b_entries
       /\ b_lac' =
            IF success
            THEN [b_lac EXCEPT ![request.bookie] =
                    Maximum({@, request.lac})]
            ELSE b_lac
       /\ messages' = (messages \ {request}) \cup {AddResp(request, success)}
       /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                     meta_version, b_fenced, clients>>

ClientReceivesAddConfirmedResponse(cid) ==
  LET c == clients[cid] IN
  \E message \in messages :
    /\ message.kind = AddEntryResponseMessage
    /\ message.client = cid
    /\ message.success
    /\ LET valid ==
            /\ message.entry \in c.pending
            /\ message.fragment = c.current_fragment
            /\ message.version = c.version
            /\ message.bookie \in CurrentEnsemble(c)
            /\ ClientHasCurrentMetadata(c)
            /\ IF c.status = STATUS_OPEN
                  THEN /\ ~message.recovery
                       /\ meta_status = STATUS_OPEN
                  ELSE /\ c.status = STATUS_IN_RECOVERY
                       /\ message.recovery
                       /\ meta_status = STATUS_IN_RECOVERY
                       /\ c.phase = PhaseWriteback
                       /\ message.entry = c.recovery_entry
       IN LET new_ack_set == c.ackers[message.entry] \cup {message.bookie}
              new_ackers ==
                [c.ackers EXCEPT ![message.entry] = new_ack_set]
              new_confirmed ==
                IF Cardinality(new_ack_set) >= AckQuorum
                THEN c.confirmed \cup {message.entry}
                ELSE c.confirmed
              new_lac ==
                ContiguousLac(c.last_confirmed, new_confirmed, c.last_pushed)
              writeback_done ==
                valid /\ c.status = STATUS_IN_RECOVERY /\
                message.entry \in new_confirmed
              new_phase ==
                IF writeback_done
                THEN IF message.entry = SendLimit
                     THEN PhaseReadyClose
                     ELSE PhaseReading
                ELSE c.phase
              new_recovery_entry ==
                IF writeback_done /\ message.entry < SendLimit
                THEN message.entry + 1
                ELSE c.recovery_entry
              new_recovery_last ==
                IF writeback_done THEN message.entry ELSE c.recovery_last
              new_pending ==
                IF message.entry \in new_confirmed
                THEN c.pending \ {message.entry}
                ELSE c.pending
              new_client ==
                [c EXCEPT !.ackers = new_ackers,
                          !.confirmed = new_confirmed,
                          !.pending = new_pending,
                          !.last_confirmed = new_lac,
                          !.phase = new_phase,
                          !.recovery_entry = new_recovery_entry,
                          !.recovery_last = new_recovery_last,
                          !.read_yes = IF writeback_done THEN {} ELSE @,
                          !.read_no = IF writeback_done THEN {} ELSE @]
          IN /\ clients' =
                    IF valid THEN [clients EXCEPT ![cid] = new_client]
                    ELSE clients
             /\ messages' = messages \ {message}
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                  b_entries, b_fenced, b_lac>>

ClientReceivesAddFencedResponse(cid) ==
  LET c == clients[cid] IN
  \E message \in messages :
    /\ message.kind = AddEntryResponseMessage
    /\ message.client = cid
    /\ ~message.success
    /\ LET valid ==
            /\ message.entry \in c.pending
            /\ message.fragment = c.current_fragment
            /\ message.version = c.version
            /\ ClientHasCurrentMetadata(c)
            /\ IF c.status = STATUS_OPEN
                  THEN /\ ~message.recovery
                       /\ meta_status = STATUS_OPEN
                  ELSE /\ c.status = STATUS_IN_RECOVERY
                       /\ message.recovery
                       /\ meta_status = STATUS_IN_RECOVERY
                       /\ c.phase = PhaseWriteback
       IN /\ clients' =
                IF valid
                THEN [clients EXCEPT ![cid] =
                       [c EXCEPT !.needs_change = TRUE,
                                 !.unavailable =
                                   c.unavailable \cup {message.bookie}]]
                ELSE clients
          /\ messages' = messages \ {message}
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                  b_entries, b_fenced, b_lac>>

ClientChangesEnsemble(cid) ==
  LET c == clients[cid] IN
  /\ c.status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
  /\ ClientHasCurrentMetadata(c)
  /\ c.needs_change
  /\ c.current_fragment = Len(c.view_fragments)
  /\ IF c.status = STATUS_OPEN
        THEN meta_status = STATUS_OPEN
        ELSE /\ meta_status = STATUS_IN_RECOVERY
             /\ c.phase = PhaseWriteback
  /\ LET first_entry ==
            IF c.status = STATUS_OPEN
            THEN c.last_confirmed + 1
            ELSE c.recovery_entry
     IN /\ CanChangeAt(meta_fragments, first_entry)
        /\ meta_version < MaxMetaVersion
        /\ \E ensemble \in ValidEnsembles :
             /\ ensemble # CurrentEnsemble(c)
             /\ ensemble \cap c.unavailable = {}
             /\ LET new_fragments ==
                    ChangedFragments(meta_fragments, first_entry, ensemble)
                IN /\ meta_status' = meta_status
                   /\ meta_fragments' = new_fragments
                   /\ meta_last_entry' = meta_last_entry
                   /\ meta_version' = meta_version + 1
                   /\ clients' = [clients EXCEPT ![cid] =
                        [c EXCEPT !.view_fragments = new_fragments,
                                  !.version = meta_version + 1,
                                  !.current_fragment = Len(new_fragments),
                                  !.ackers = ClearAcks(c.ackers, c.pending),
                                  !.needs_change = FALSE]]
                   /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>

ClientResendsPendingAddOp(cid) ==
  LET c == clients[cid] IN
  /\ c.status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
  /\ ClientHasCurrentMetadata(c)
  /\ c.current_fragment = Len(c.view_fragments)
  /\ ~c.needs_change
  /\ IF c.status = STATUS_OPEN
        THEN meta_status = STATUS_OPEN
        ELSE /\ meta_status = STATUS_IN_RECOVERY
             /\ c.phase = PhaseWriteback
  /\ \E entry \in c.pending :
       /\ ~HasAddTraffic(c, entry)
       /\ messages' = messages \cup
            {AddReq(c, entry, bookie, IsRecovery(c)) :
              bookie \in CurrentEnsemble(c)}
       /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                     meta_version, b_entries, b_fenced, b_lac, clients>>

ClientClosesLedgerSuccess(cid) ==
  LET c == clients[cid] IN
  /\ c.status = STATUS_OPEN
  /\ meta_status = STATUS_OPEN
  /\ ClientHasCurrentMetadata(c)
  /\ c.pending = {}
  /\ c.last_pushed = c.last_confirmed
  /\ ~c.needs_change
  /\ meta_version < MaxMetaVersion
  /\ meta_status' = STATUS_CLOSED
  /\ meta_fragments' = meta_fragments
  /\ meta_last_entry' = c.last_confirmed
  /\ meta_version' = meta_version + 1
  /\ clients' = [clients EXCEPT ![cid] =
       [c EXCEPT !.view_status = STATUS_CLOSED,
                 !.view_last_entry = c.last_confirmed,
                 !.version = meta_version + 1,
                 !.status = STATUS_CLOSED,
                 !.phase = PhaseNone]]
  /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>

ClientClosesLedgerFail(cid) ==
  LET c == clients[cid] IN
  /\ (c.status = STATUS_OPEN /\
      (meta_status # STATUS_OPEN \/ ~ClientHasCurrentMetadata(c))) \/
     (c.status = STATUS_IN_RECOVERY /\
      (meta_status # STATUS_IN_RECOVERY \/ ~ClientHasCurrentMetadata(c)))
  /\ clients' = [clients EXCEPT ![cid] =
       [c EXCEPT !.status =
                    IF c.status = STATUS_OPEN
                    THEN CLIENT_WITHDRAWN
                    ELSE RECOVERY_ABORTED,
                 !.pending = {},
                 !.needs_change = FALSE,
                 !.phase = PhaseNone]]
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                b_entries, b_fenced, b_lac, messages>>

ClientStartsRecovery(cid) ==
  LET old_client == clients[cid] IN
  /\ meta_status = STATUS_OPEN
  /\ old_client.status \in {Nil, STATUS_OPEN, CLIENT_WITHDRAWN}
  /\ Len(meta_fragments) > 0
  /\ meta_version < MaxMetaVersion
  /\ LET c == RecoveryStart(old_client) IN
     /\ meta_status' = STATUS_IN_RECOVERY
     /\ meta_fragments' = meta_fragments
     /\ meta_last_entry' = meta_last_entry
     /\ meta_version' = meta_version + 1
     /\ clients' = [clients EXCEPT ![cid] = c]
     /\ messages' = messages \cup
          {FenceReq(c, bookie) : bookie \in CurrentEnsemble(c)}
     /\ UNCHANGED <<b_entries, b_fenced, b_lac>>

BookieProcessesFenceRequest(request) ==
  /\ request \in messages
  /\ request.kind = FenceRequestMessage
  /\ b_fenced' = [b_fenced EXCEPT ![request.bookie] = TRUE]
  /\ messages' = (messages \ {request}) \cup
       {FenceResp(request, b_lac[request.bookie])}
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                b_entries, b_lac, clients>>

ClientReceivesFencingReadLacResponse(cid) ==
  LET c == clients[cid] IN
  \E message \in messages :
    /\ message.kind = FenceResponseMessage
    /\ message.client = cid
    /\ LET valid ==
            /\ c.status = STATUS_IN_RECOVERY
            /\ c.phase = PhaseFencing
            /\ ClientHasCurrentMetadata(c)
            /\ meta_status = STATUS_IN_RECOVERY
            /\ message.fragment = c.current_fragment
            /\ message.version = c.version
       IN LET new_fenced == c.fenced \cup {message.bookie}
              new_lacs ==
                [c.fence_lacs EXCEPT ![message.bookie] = message.lac]
              enough == Cardinality(new_fenced) >= FenceCoverage
              fence_lac ==
                IF new_fenced = {} THEN 0
                ELSE Maximum({new_lacs[bookie] : bookie \in new_fenced})
              safe_lac == Maximum({fence_lac, GlobalAcknowledgedLac})
              ready_to_close == enough /\ safe_lac = SendLimit
              new_client ==
                [c EXCEPT !.fenced = new_fenced,
                          !.fence_lacs = new_lacs,
                          !.last_confirmed =
                            IF enough THEN Maximum({@, safe_lac}) ELSE @,
                          !.last_pushed =
                            IF enough THEN Maximum({@, safe_lac}) ELSE @,
                          !.recovery_last =
                            IF enough THEN Maximum({@, safe_lac}) ELSE @,
                          !.recovery_entry =
                            IF enough /\ safe_lac < SendLimit
                            THEN safe_lac + 1 ELSE @,
                          !.phase =
                            IF ready_to_close THEN PhaseReadyClose
                            ELSE IF enough THEN PhaseReading ELSE @]
          IN /\ clients' =
                    IF valid THEN [clients EXCEPT ![cid] = new_client]
                    ELSE clients
             /\ messages' = messages \ {message}
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                  b_entries, b_fenced, b_lac>>

ClientSendsRecoveryReadRequests(cid) ==
  LET c == clients[cid] IN
  /\ c.status = STATUS_IN_RECOVERY
  /\ c.phase = PhaseReading
  /\ ClientHasCurrentMetadata(c)
  /\ meta_status = STATUS_IN_RECOVERY
  /\ c.recovery_entry \in EntryIds
  /\ ~HasReadTraffic(c)
  /\ messages' = messages \cup
       {ReadReq(c, c.recovery_entry, bookie) :
         bookie \in CurrentEnsemble(c)}
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                b_entries, b_fenced, b_lac, clients>>

BookieProcessesReadRequest(request) ==
  /\ request \in messages
  /\ request.kind = ReadRequestMessage
  /\ b_fenced' = [b_fenced EXCEPT ![request.bookie] = TRUE]
  /\ messages' = (messages \ {request}) \cup
       {ReadResp(request,
                 IF request.entry \in b_entries[request.bookie]
                 THEN request.entry ELSE NoSuchEntry)}
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                b_entries, b_lac, clients>>

ClientReceivesRecoveryReadResponse(cid) ==
  LET c == clients[cid] IN
  \E message \in messages :
    /\ message.kind = ReadResponseMessage
    /\ message.client = cid
    /\ LET valid ==
            /\ c.status = STATUS_IN_RECOVERY
            /\ c.phase = PhaseReading
            /\ ClientHasCurrentMetadata(c)
            /\ meta_status = STATUS_IN_RECOVERY
            /\ message.entry = c.recovery_entry
            /\ message.fragment = c.current_fragment
            /\ message.version = c.version
            /\ message.bookie \in CurrentEnsemble(c)
       IN LET new_yes ==
                IF message.value = NoSuchEntry
                THEN c.read_yes
                ELSE c.read_yes \cup {message.bookie}
              new_no ==
                IF message.value = NoSuchEntry
                THEN c.read_no \cup {message.bookie}
                ELSE c.read_no
              found_entry == new_yes # {}
              no_entry == ~found_entry /\
                          Cardinality(new_no) >= FenceCoverage
              new_client ==
                IF found_entry THEN
                  [c EXCEPT !.read_yes = new_yes,
                            !.read_no = new_no,
                            !.phase = PhaseWriteback,
                            !.pending = {c.recovery_entry},
                            !.last_pushed = c.recovery_entry,
                            !.ackers =
                              [c.ackers EXCEPT ![c.recovery_entry] = {}],
                            !.needs_change = FALSE]
                ELSE IF no_entry THEN
                  [c EXCEPT !.read_yes = new_yes,
                            !.read_no = new_no,
                            !.phase = PhaseReadyClose,
                            !.recovery_last =
                              Maximum({@, c.recovery_entry - 1})]
                ELSE
                  [c EXCEPT !.read_yes = new_yes,
                            !.read_no = new_no]
          IN /\ clients' =
                    IF valid THEN [clients EXCEPT ![cid] = new_client]
                    ELSE clients
             /\ messages' = messages \ {message}
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                  b_entries, b_fenced, b_lac>>

ClientWritesBackEntry(cid) ==
  LET c == clients[cid] IN
  /\ c.status = STATUS_IN_RECOVERY
  /\ c.phase = PhaseWriteback
  /\ ClientHasCurrentMetadata(c)
  /\ meta_status = STATUS_IN_RECOVERY
  /\ c.recovery_entry \in c.pending
  /\ ~c.needs_change
  /\ ~HasAddTraffic(c, c.recovery_entry)
  /\ messages' = messages \cup
       {AddReq(c, c.recovery_entry, bookie, TRUE) :
         bookie \in CurrentEnsemble(c)}
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                b_entries, b_fenced, b_lac, clients>>

RecoveryClientClosesLedger(cid) ==
  LET c == clients[cid] IN
  /\ c.status = STATUS_IN_RECOVERY
  /\ c.phase = PhaseReadyClose
  /\ ClientHasCurrentMetadata(c)
  /\ meta_status = STATUS_IN_RECOVERY
  /\ c.pending = {}
  /\ meta_version < MaxMetaVersion
  /\ LET last_entry == Maximum({c.recovery_last, GlobalAcknowledgedLac}) IN
     /\ meta_status' = STATUS_CLOSED
     /\ meta_fragments' = meta_fragments
     /\ meta_last_entry' = last_entry
     /\ meta_version' = meta_version + 1
     /\ clients' = [clients EXCEPT ![cid] =
          [c EXCEPT !.view_status = STATUS_CLOSED,
                    !.view_last_entry = last_entry,
                    !.version = meta_version + 1,
                    !.status = STATUS_CLOSED,
                    !.last_pushed = Maximum({@, last_entry}),
                    !.last_confirmed = last_entry,
                    !.phase = PhaseNone,
                    !.needs_change = FALSE]]
     /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>

\* The set network keeps delayed messages.  This action removes messages that
\* cannot affect a live client.  It also models an unavailable peer.
DiscardObsoleteMessage(message) ==
  /\ message \in messages
  /\ \E cid \in Clients :
       /\ message.client = cid
       /\ clients[cid].status \in {STATUS_CLOSED, CLIENT_WITHDRAWN,
                                    RECOVERY_ABORTED}
  /\ messages' = messages \ {message}
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                b_entries, b_fenced, b_lac, clients>>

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
  \/ \E request \in messages : BookieProcessesAddRequest(request)
  \/ \E request \in messages : BookieProcessesFenceRequest(request)
  \/ \E request \in messages : BookieProcessesReadRequest(request)

Spec == Init /\ [][Next]_vars

NoDivergenceBetweenClientAndMetaData ==
  \A cid \in Clients :
    clients[cid].version = meta_version =>
      /\ clients[cid].view_status = meta_status
      /\ clients[cid].view_fragments = meta_fragments
      /\ clients[cid].view_last_entry = meta_last_entry

AllAckedEntriesAreReadable ==
  /\ \A entry \in AcknowledgedEntries :
       /\ meta_status # Nil
       /\ Cardinality({bookie \in EnsembleFor(entry, meta_fragments) :
                        entry \in b_entries[bookie]}) >= AckQuorum
  /\ meta_status = STATUS_CLOSED =>
       \A entry \in AcknowledgedEntries : entry <= meta_last_entry

TypeOK ==
  /\ AckQuorum \in 1..WriteQuorum
  /\ WriteQuorum \in 1..Cardinality(Bookies)
  /\ SendLimit \in Nat
  /\ InflightLimit \in 1..(SendLimit + 1)
  /\ MetadataOK
  /\ b_entries \in [Bookies -> SUBSET EntryIds]
  /\ b_fenced \in [Bookies -> BOOLEAN]
  /\ b_lac \in [Bookies -> (0..SendLimit)]
  /\ clients \in [Clients -> ClientRecordType]
  /\ \A cid \in Clients :
       /\ ClientOK(clients[cid])
       /\ clients[cid].id = cid
  /\ messages \subseteq MessageType

\* O38 is the complete safety invariant used by the model.
O38 == TypeOK /\ NoDivergenceBetweenClientAndMetaData /\
       AllAckedEntriesAreReadable

Liveness ==
  <>(\A cid \in Clients :
       clients[cid].status \notin {STATUS_OPEN, STATUS_IN_RECOVERY})

\* Compatibility names for the observable, anonymized interface.
V1 == meta_status
V2 == meta_fragments
V3 == meta_last_entry
V4 == meta_version
V5 == b_entries
V6 == b_fenced
V7 == b_lac
V8 == clients
V9 == messages

O1(c, entry_id, bookie) == entry_id \in b_entries[bookie]
O2 == EntryIds
O3 == ValidEnsembles
O4 == FenceCoverage
O5 == MaxMetaVersion
O6 == AcknowledgedEntries
O7(ensemble, entry_id) ==
  Cardinality({bookie \in ensemble : entry_id \in b_entries[bookie]}) >= AckQuorum
O8 == MetadataOK
O9 == \A cid \in Clients : ClientOK(clients[cid])
O10 == messages \subseteq MessageType
O11(fragment_id, fragments) == fragment_id \in 1..Len(fragments)
O12(entry_id, fragments) == FragmentFor(entry_id, fragments)
O13(c, entry, ensemble, recovery) ==
  {AddReq(c, entry, bookie, recovery) : bookie \in ensemble}
O14(add_entry_msg, success) == AddResp(add_entry_msg, success)
O15(c, ensemble) == ensemble = CurrentEnsemble(c)
O16(msg) == msg.kind = AddEntryRequestMessage
O17(msg) == msg.kind = AddEntryResponseMessage
O18(c, entry_id, ensemble) ==
  \A bookie \in ensemble : AddReq(c, entry_id, bookie, IsRecovery(c)) \in messages
O19(s, cohort_size) == Cardinality(s) >= cohort_size
O20(cid) == ClientHasCurrentMetadata(clients[cid])
O21(confirmed) == confirmed \subseteq EntryIds
O22(c, confirmed, lac) == ContiguousLac(lac, confirmed, c.last_pushed)
O23(op, curr_fragment) == op.fragment = curr_fragment
O24 == GlobalAcknowledgedLac
O25 == FragmentsOK(meta_fragments)
O26 == TypeOK
O27(c) == ClientOK(c)
O28(c, msg, responses) == msg \in responses /\ msg.client = c.id
O29(c, op) == op.client = c.id /\ op.version = c.version
O30 == NoDivergenceBetweenClientAndMetaData
O31 == AllAckedEntriesAreReadable
O32 == \A bookie \in Bookies : b_fenced[bookie] \in BOOLEAN
O33(c, responses) == {msg \in responses : msg.client = c.id}
O34 == \A cid \in Clients : clients[cid].last_confirmed <= SendLimit
O35(include_bookies, exclude_bookies) ==
  {ensemble \in ValidEnsembles :
    include_bookies \subseteq ensemble /\ ensemble \cap exclude_bookies = {}}
O36(c, pending_op) == pending_op \in c.pending
O37 == \A cid \in Clients : clients[cid].pending \subseteq EntryIds
O39(c, first_entry_id, new_ensemble) ==
  ChangedFragments(c.view_fragments, first_entry_id, new_ensemble)
O40 == Liveness
O41 == O38

A1 == Init
A2 == \E cid \in Clients : ClientCreatesLedger(cid)
A3 == \E cid \in Clients : ClientSendsAddEntryRequests(cid)
A4 == \E request \in messages : BookieProcessesAddRequest(request)
A5(c, recovery) ==
  \E entry \in EntryIds : \E bookie \in Bookies : AddReq(c, entry, bookie, recovery)
A6(cid) == ClientCreatesLedger(cid)
A7(cid) == ClientSendsAddEntryRequests(cid)
A8(cid) == ClientReceivesAddConfirmedResponse(cid)
A9(cid) == ClientReceivesAddFencedResponse(cid)
A10(cid) == ClientChangesEnsemble(cid)
A11(cid) == ClientResendsPendingAddOp(cid)
A12(cid) == ClientClosesLedgerSuccess(cid)
A13(cid) == ClientClosesLedgerFail(cid)
A14(cid) == ClientStartsRecovery(cid)
A15(cid) == ClientReceivesFencingReadLacResponse(cid)
A16(cid) == ClientSendsRecoveryReadRequests(cid)
A17(cid) == ClientReceivesRecoveryReadResponse(cid)
A18(cid) == ClientWritesBackEntry(cid)
A19(include_bookies, exclude_bookies) == O35(include_bookies, exclude_bookies)
A20 == \E cid \in Clients : RecoveryClientClosesLedger(cid)
A21 == \E request \in messages : BookieProcessesFenceRequest(request)
A22(c, msg, responses) == msg \in responses /\ msg.client = c.id
A23(c, msg, responses) == msg \in responses /\ msg.client = c.id
A24(c, msg, responses) == msg \in responses /\ msg.client = c.id
A25(c, is_recovery) == IsRecovery(c) = is_recovery
A26(cid) == ClientClosesLedgerSuccess(cid)
A27(cid) == ClientClosesLedgerFail(cid)
A28(cid) == ClientStartsRecovery(cid)
A29(cid) == RecoveryClientClosesLedger(cid)
A30(c, is_recovery) == IsRecovery(c) = is_recovery
A31(c, entry) == entry \in c.pending
A32(ensemble, include_bookies, exclude_bookies) ==
  ensemble \in O35(include_bookies, exclude_bookies)

=================================================
