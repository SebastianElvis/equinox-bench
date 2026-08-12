----------------------------- MODULE Solution -----------------------------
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

V1 == meta_status
V2 == meta_fragments
V3 == meta_last_entry
V4 == meta_version
V5 == b_entries
V6 == b_fenced
V7 == b_lac
V8 == clients
V9 == messages

Entries == 1..SendLimit
EntryPoints == 1..(SendLimit + 1)
LacValues == 0..SendLimit
CoverageSize == WriteQuorum - AckQuorum + 1
MaxVersion == 4 + SendLimit + Cardinality(Bookies) * Cardinality(Clients)
Versions == 0..MaxVersion

ValidEnsembles ==
    {ensemble \in SUBSET Bookies : Cardinality(ensemble) = WriteQuorum}

Symmetry ==
    {[value \in Bookies \cup Clients |->
        IF value \in Bookies
        THEN bookie_permutation[value]
        ELSE client_permutation[value]] :
      bookie_permutation \in Permutations(Bookies),
      client_permutation \in Permutations(Clients)}

FragmentType ==
    [first_entry : EntryPoints,
     ensemble    : ValidEnsembles]

BoundedFragmentSequences ==
    UNION {[1..n -> FragmentType] : n \in 0..(SendLimit + 1)}

OrderedFragments(fragments) ==
    /\ fragments \in BoundedFragmentSequences
    /\ \A i \in 1..(Len(fragments) - 1) :
           fragments[i].first_entry < fragments[i + 1].first_entry

ClientStatuses ==
    {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED,
     CLIENT_WITHDRAWN, RECOVERY_ABORTED}

MetadataStatuses == {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED}

Phases ==
    {"idle", "fencing", "read_ready", "reading", "write_ready",
     "writing", "close_ready", "done"}

ClientType ==
    [view_status           : MetadataStatuses,
     view_fragments        : BoundedFragmentSequences,
     view_last_entry       : LacValues \cup {Nil},
     view_version          : Versions,
     status                : ClientStatuses,
     current_fragment      : 0..(SendLimit + 1),
     pending               : SUBSET Entries,
     last_add_pushed       : LacValues,
     last_add_confirmed    : LacValues,
     acknowledgers         : [Entries -> SUBSET Bookies],
     confirmed             : SUBSET Entries,
     application_acked     : SUBSET Entries,
     op_ensemble           : [Entries -> SUBSET Bookies],
     op_fragment           : [Entries -> 0..(SendLimit + 1)],
     op_recovery           : [Entries -> BOOLEAN],
     op_sent               : [Entries -> BOOLEAN],
     needs_ensemble_change : BOOLEAN,
     failed_bookies        : SUBSET Bookies,
     confirmed_fences      : SUBSET Bookies,
     fence_lacs            : [Bookies -> LacValues \cup {Unknown}],
     phase                 : Phases,
     recovery_entry        : EntryPoints,
     read_positive         : SUBSET Bookies,
     read_negative         : SUBSET Bookies,
     recovery_value        : Entries \cup
                             {Unknown, NoSuchEntry, NeedMoreResponses},
     close_at              : LacValues]

AddRequestType ==
    [kind      : {AddEntryRequestMessage},
     client    : Clients,
     bookie    : Bookies,
     entry     : Entries,
     lac       : LacValues,
     recovery  : BOOLEAN,
     fragment  : EntryPoints,
     ensemble  : ValidEnsembles,
     version   : Versions]

AddResponseType ==
    [kind      : {AddEntryResponseMessage},
     client    : Clients,
     bookie    : Bookies,
     entry     : Entries,
     success   : BOOLEAN,
     fenced    : BOOLEAN,
     recovery  : BOOLEAN,
     fragment  : EntryPoints,
     version   : Versions]

FenceRequestType ==
    [kind    : {FenceRequestMessage},
     client  : Clients,
     bookie  : Bookies,
     version : Versions]

FenceResponseType ==
    [kind    : {FenceResponseMessage},
     client  : Clients,
     bookie  : Bookies,
     lac     : LacValues,
     version : Versions]

ReadRequestType ==
    [kind     : {ReadRequestMessage},
     client   : Clients,
     bookie   : Bookies,
     entry    : Entries,
     fragment : EntryPoints,
     version  : Versions]

ReadResponseType ==
    [kind     : {ReadResponseMessage},
     client   : Clients,
     bookie   : Bookies,
     entry    : Entries,
     result   : {OK, NoSuchEntry},
     fragment : EntryPoints,
     version  : Versions]

MessageType ==
    AddRequestType \cup AddResponseType \cup
    FenceRequestType \cup FenceResponseType \cup
    ReadRequestType \cup ReadResponseType

EmptyClient ==
    [view_status           |-> Nil,
     view_fragments        |-> <<>>,
     view_last_entry       |-> Nil,
     view_version          |-> 0,
     status                |-> Nil,
     current_fragment      |-> 0,
     pending               |-> {},
     last_add_pushed       |-> 0,
     last_add_confirmed    |-> 0,
     acknowledgers         |-> [entry \in Entries |-> {}],
     confirmed             |-> {},
     application_acked     |-> {},
     op_ensemble           |-> [entry \in Entries |-> {}],
     op_fragment           |-> [entry \in Entries |-> 0],
     op_recovery           |-> [entry \in Entries |-> FALSE],
     op_sent               |-> [entry \in Entries |-> FALSE],
     needs_ensemble_change |-> FALSE,
     failed_bookies        |-> {},
     confirmed_fences      |-> {},
     fence_lacs            |-> [bookie \in Bookies |-> Unknown],
     phase                 |-> "idle",
     recovery_entry        |-> 1,
     read_positive         |-> {},
     read_negative         |-> {},
     recovery_value        |-> Unknown,
     close_at              |-> 0]

SetMaximum(values) ==
    IF values = {}
    THEN 0
    ELSE CHOOSE value \in values : \A other \in values : other <= value

SetMinimum(values) ==
    CHOOSE value \in values : \A other \in values : value <= other

MaxNat(left, right) == IF left >= right THEN left ELSE right

AdvanceLac(confirmed, lac) ==
    lac + Cardinality(
        {entry \in (lac + 1)..SendLimit :
            \A prior \in (lac + 1)..entry : prior \in confirmed})

FragmentIndex(entry, fragments) ==
    CHOOSE index \in DOMAIN fragments :
        /\ fragments[index].first_entry <= entry
        /\ \/ index = Len(fragments)
           \/ entry < fragments[index + 1].first_entry

FragmentFor(entry, fragments) == fragments[FragmentIndex(entry, fragments)]
EnsembleFor(entry, fragments) == FragmentFor(entry, fragments).ensemble

Cohorts(bookie_set, cohort_size) ==
    {cohort \in SUBSET bookie_set : Cardinality(cohort) = cohort_size}

PrefixBefore(fragments, first_entry) ==
    Cardinality({index \in DOMAIN fragments :
                    fragments[index].first_entry < first_entry})

ReplaceFragments(fragments, first_entry, new_ensemble) ==
    LET prefix_length == PrefixBefore(fragments, first_entry)
        prefix == IF prefix_length = 0
                  THEN <<>>
                  ELSE SubSeq(fragments, 1, prefix_length)
    IN Append(prefix,
              [first_entry |-> first_entry, ensemble |-> new_ensemble])

AddRequests(cid, entry, ensemble, lac, recovery, fragment, version) ==
    {[kind      |-> AddEntryRequestMessage,
      client    |-> cid,
      bookie    |-> bookie,
      entry     |-> entry,
      lac       |-> lac,
      recovery  |-> recovery,
      fragment  |-> fragment,
      ensemble  |-> ensemble,
      version   |-> version] : bookie \in ensemble}

FenceRequests(cid, ensemble, version) ==
    {[kind    |-> FenceRequestMessage,
      client  |-> cid,
      bookie  |-> bookie,
      version |-> version] : bookie \in ensemble}

ReadRequests(cid, entry, fragment, ensemble, version) ==
    {[kind     |-> ReadRequestMessage,
      client   |-> cid,
      bookie   |-> bookie,
      entry    |-> entry,
      fragment |-> fragment,
      version  |-> version] : bookie \in ensemble}

MessagesWithoutAdd(messages_set, cid, entry, version) ==
    {msg \in messages_set :
        \/ msg.kind \notin
              {AddEntryRequestMessage, AddEntryResponseMessage}
        \/ msg.client # cid
        \/ msg.version # version
        \/ msg.entry # entry}

MessagesWithoutFence(messages_set, cid, version) ==
    {msg \in messages_set :
        \/ msg.kind \notin {FenceRequestMessage, FenceResponseMessage}
        \/ msg.client # cid
        \/ msg.version # version}

MessagesWithoutRead(messages_set, cid, entry, version) ==
    {msg \in messages_set :
        \/ msg.kind \notin {ReadRequestMessage, ReadResponseMessage}
        \/ msg.client # cid
        \/ msg.version # version
        \/ msg.entry # entry}

CurrentMetadataMatches(client) ==
    /\ client.view_status = meta_status
    /\ client.view_fragments = meta_fragments
    /\ client.view_last_entry = meta_last_entry
    /\ client.view_version = meta_version

ClientModeIs(client, is_recovery) ==
    IF is_recovery
    THEN client.status = STATUS_IN_RECOVERY
    ELSE client.status = STATUS_OPEN

ApplicableResponse(client, msg) ==
    /\ msg.entry \in client.pending
    /\ msg.version = client.view_version
    /\ msg.fragment = client.op_fragment[msg.entry]
    /\ msg.bookie \in client.op_ensemble[msg.entry]
    /\ msg.recovery = client.op_recovery[msg.entry]

StoredCount(entry, ensemble) ==
    Cardinality({bookie \in ensemble : entry \in b_entries[bookie]})

SafeApplicationAck(client, entry) ==
    \/ CurrentMetadataMatches(client)
    \/ /\ Len(meta_fragments) > 0
       /\ StoredCount(entry, EnsembleFor(entry, meta_fragments)) >= AckQuorum

EnsemblePreservesAcknowledged(first_entry, ensemble) ==
    \A cid \in Clients :
        \A entry \in clients[cid].application_acked :
            (entry >= first_entry) => StoredCount(entry, ensemble) >= AckQuorum

EnsemblePreservesPotential(client, first_entry, ensemble) ==
    \A entry \in first_entry..SendLimit :
        StoredCount(entry, client.op_ensemble[first_entry]) >= AckQuorum =>
            StoredCount(entry, ensemble) >= AckQuorum

CandidateEnsemble(client, first_entry, ensemble) ==
    /\ ensemble \in ValidEnsembles
    /\ ensemble # client.op_ensemble[first_entry]
    /\ (client.op_ensemble[first_entry] \ client.failed_bookies)
          \subseteq ensemble
    /\ ensemble \cap client.failed_bookies = {}
    /\ EnsemblePreservesAcknowledged(first_entry, ensemble)
    /\ EnsemblePreservesPotential(client, first_entry, ensemble)

HasCandidateEnsemble(client) ==
    /\ client.pending # {}
    /\ \E ensemble \in ValidEnsembles :
          CandidateEnsemble(client, SetMinimum(client.pending), ensemble)

InitMetadata ==
    /\ meta_status = Nil
    /\ meta_fragments = <<>>
    /\ meta_last_entry = Nil
    /\ meta_version = 0

InitBookies ==
    /\ b_entries = [bookie \in Bookies |-> {}]
    /\ b_fenced = [bookie \in Bookies |-> FALSE]
    /\ b_lac = [bookie \in Bookies |-> 0]

InitClients == clients = [cid \in Clients |-> EmptyClient]
InitMessages == messages = {}

Init ==
    /\ InitMetadata
    /\ InitBookies
    /\ InitClients
    /\ InitMessages

ClientCreatesLedger(cid) ==
    /\ cid \in Clients
    /\ meta_status = Nil
    /\ clients[cid].status = Nil
    /\ meta_version < MaxVersion
    /\ \E ensemble \in ValidEnsembles :
        LET fragments ==
                <<[first_entry |-> 1, ensemble |-> ensemble]>>
            new_client ==
                [EmptyClient EXCEPT
                    !.view_status = STATUS_OPEN,
                    !.view_fragments = fragments,
                    !.view_last_entry = Nil,
                    !.view_version = meta_version + 1,
                    !.status = STATUS_OPEN,
                    !.current_fragment = 1,
                    !.phase = "idle"]
        IN /\ meta_status' = STATUS_OPEN
           /\ meta_fragments' = fragments
           /\ meta_last_entry' = Nil
           /\ meta_version' = meta_version + 1
           /\ clients' = [clients EXCEPT ![cid] = new_client]
    /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>

ClientSendsAddEntryRequests(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status = STATUS_OPEN
    /\ clients[cid].view_status = STATUS_OPEN
    /\ clients[cid].last_add_pushed < SendLimit
    /\ Cardinality(clients[cid].pending) < InflightLimit
    /\ ~clients[cid].needs_ensemble_change
    /\ LET client == clients[cid]
           entry == client.last_add_pushed + 1
           fragment == FragmentFor(entry, client.view_fragments)
           ensemble == fragment.ensemble
           new_client ==
               [client EXCEPT
                   !.pending = @ \cup {entry},
                   !.last_add_pushed = entry,
                   !.acknowledgers = [@ EXCEPT ![entry] = {}],
                   !.confirmed = @ \ {entry},
                   !.op_ensemble = [@ EXCEPT ![entry] = ensemble],
                   !.op_fragment = [@ EXCEPT
                                         ![entry] = fragment.first_entry],
                   !.op_recovery = [@ EXCEPT ![entry] = FALSE],
                   !.op_sent = [@ EXCEPT ![entry] = TRUE]]
       IN /\ clients' = [clients EXCEPT ![cid] = new_client]
          /\ messages' = messages \cup
                 AddRequests(cid, entry, ensemble,
                             client.last_add_confirmed, FALSE,
                             fragment.first_entry, client.view_version)
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, b_entries, b_fenced, b_lac>>

ClientReceivesAddConfirmedResponse(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ \E msg \in messages :
        /\ msg.kind = AddEntryResponseMessage
        /\ msg.client = cid
        /\ msg.success
        /\ ApplicableResponse(clients[cid], msg)
        /\ LET client == clients[cid]
               entry == msg.entry
               new_acknowledgers ==
                   [client.acknowledgers EXCEPT
                       ![entry] = @ \cup {msg.bookie}]
               reaches_quorum ==
                   /\ Cardinality(new_acknowledgers[entry]) >= AckQuorum
                   /\ \/ client.op_recovery[entry]
                      \/ SafeApplicationAck(client, entry)
               new_confirmed ==
                   IF reaches_quorum
                   THEN client.confirmed \cup {entry}
                   ELSE client.confirmed
               new_application_acked ==
                   IF reaches_quorum /\ ~client.op_recovery[entry]
                   THEN client.application_acked \cup {entry}
                   ELSE client.application_acked
               new_lac == AdvanceLac(new_confirmed,
                                     client.last_add_confirmed)
               new_pending ==
                   {pending_entry \in client.pending : pending_entry > new_lac}
               recovery_done ==
                   /\ reaches_quorum
                   /\ client.op_recovery[entry]
                   /\ entry = client.recovery_entry
                   /\ new_lac >= entry
               new_client ==
                   [client EXCEPT
                       !.acknowledgers = new_acknowledgers,
                       !.confirmed = new_confirmed,
                       !.application_acked = new_application_acked,
                       !.last_add_confirmed = new_lac,
                       !.pending = new_pending,
                       !.phase = IF recovery_done
                                 THEN "read_ready"
                                 ELSE @,
                       !.recovery_entry = IF recovery_done
                                         THEN entry + 1
                                         ELSE @,
                       !.read_positive = IF recovery_done THEN {} ELSE @,
                       !.read_negative = IF recovery_done THEN {} ELSE @,
                       !.recovery_value = IF recovery_done THEN Unknown ELSE @]
           IN /\ clients' = [clients EXCEPT ![cid] = new_client]
              /\ messages' =
                     IF reaches_quorum
                     THEN MessagesWithoutAdd(messages, cid, entry,
                                             client.view_version)
                     ELSE messages \ {msg}
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, b_entries, b_fenced, b_lac>>

ClientReceivesAddFencedResponse(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ \E msg \in messages :
        /\ msg.kind = AddEntryResponseMessage
        /\ msg.client = cid
        /\ ~msg.success
        /\ ApplicableResponse(clients[cid], msg)
        /\ LET client == clients[cid]
               new_client ==
                   [client EXCEPT
                       !.needs_ensemble_change = TRUE,
                       !.failed_bookies = @ \cup {msg.bookie},
                       !.op_sent = [@ EXCEPT ![msg.entry] = FALSE]]
           IN /\ clients' = [clients EXCEPT ![cid] = new_client]
              /\ messages' = MessagesWithoutAdd(
                     messages, cid, msg.entry, clients[cid].view_version)
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, b_entries, b_fenced, b_lac>>

ClientChangesEnsemble(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ clients[cid].needs_ensemble_change
    /\ clients[cid].pending # {}
    /\ CurrentMetadataMatches(clients[cid])
    /\ meta_status = clients[cid].status
    /\ meta_version < MaxVersion
    /\ LET client == clients[cid]
           first_entry == SetMinimum(client.pending)
       IN \E new_ensemble \in ValidEnsembles :
              /\ CandidateEnsemble(client, first_entry, new_ensemble)
              /\ LET new_fragments ==
                         ReplaceFragments(meta_fragments, first_entry,
                                          new_ensemble)
                     affected ==
                         {entry \in client.pending : entry >= first_entry}
                     new_acknowledgers ==
                         [entry \in Entries |->
                             IF entry \in affected
                             THEN client.acknowledgers[entry] \cap new_ensemble
                             ELSE client.acknowledgers[entry]]
                     new_confirmed ==
                         {entry \in client.confirmed :
                             \/ entry < first_entry
                             \/ Cardinality(new_acknowledgers[entry]) >=
                                   AckQuorum}
                     new_client ==
                         [client EXCEPT
                             !.view_fragments = new_fragments,
                             !.view_version = meta_version + 1,
                             !.current_fragment = first_entry,
                             !.acknowledgers = new_acknowledgers,
                             !.confirmed = new_confirmed,
                             !.op_ensemble =
                                 [entry \in Entries |->
                                     IF entry \in affected
                                     THEN new_ensemble
                                     ELSE client.op_ensemble[entry]],
                             !.op_fragment =
                                 [entry \in Entries |->
                                     IF entry \in affected
                                     THEN first_entry
                                     ELSE client.op_fragment[entry]],
                             !.op_sent =
                                 [entry \in Entries |->
                                     IF entry \in affected
                                     THEN FALSE
                                     ELSE client.op_sent[entry]],
                             !.needs_ensemble_change = FALSE]
                 IN /\ meta_fragments' = new_fragments
                    /\ meta_version' = meta_version + 1
                    /\ clients' = [clients EXCEPT ![cid] = new_client]
                    /\ UNCHANGED
                          <<meta_status, meta_last_entry, b_entries,
                            b_fenced, b_lac, messages>>

ClientResendsPendingAddOp(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ ~clients[cid].needs_ensemble_change
    /\ \E entry \in clients[cid].pending :
        /\ ~clients[cid].op_sent[entry]
        /\ LET client == clients[cid]
               ensemble == client.op_ensemble[entry]
               fragment == client.op_fragment[entry]
               new_client ==
                   [client EXCEPT
                       !.op_sent = [@ EXCEPT ![entry] = TRUE]]
           IN /\ clients' = [clients EXCEPT ![cid] = new_client]
              /\ messages' = messages \cup
                     AddRequests(cid, entry, ensemble,
                                 client.last_add_confirmed,
                                 client.op_recovery[entry], fragment,
                                 client.view_version)
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, b_entries, b_fenced, b_lac>>

ClientClosesLedgerSuccess(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status = STATUS_OPEN
    /\ CurrentMetadataMatches(clients[cid])
    /\ meta_status = STATUS_OPEN
    /\ clients[cid].pending = {}
    /\ clients[cid].last_add_confirmed = clients[cid].last_add_pushed
    /\ meta_version < MaxVersion
    /\ LET client == clients[cid]
           final_entry == client.last_add_confirmed
           new_client ==
               [client EXCEPT
                   !.view_status = STATUS_CLOSED,
                   !.view_last_entry = final_entry,
                   !.view_version = meta_version + 1,
                   !.status = STATUS_CLOSED,
                   !.phase = "done",
                   !.close_at = final_entry]
       IN /\ meta_status' = STATUS_CLOSED
          /\ meta_last_entry' = final_entry
          /\ meta_version' = meta_version + 1
          /\ clients' = [clients EXCEPT ![cid] = new_client]
    /\ UNCHANGED <<meta_fragments, b_entries, b_fenced, b_lac, messages>>

ClientClosesLedgerFail(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ \/ ~CurrentMetadataMatches(clients[cid])
       \/ /\ clients[cid].needs_ensemble_change
          /\ ~HasCandidateEnsemble(clients[cid])
    /\ LET client == clients[cid]
           failed_status ==
               IF client.status = STATUS_IN_RECOVERY
               THEN RECOVERY_ABORTED
               ELSE CLIENT_WITHDRAWN
           new_client ==
               [client EXCEPT
                   !.status = failed_status,
                   !.phase = "done"]
       IN clients' = [clients EXCEPT ![cid] = new_client]
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, b_entries, b_fenced, b_lac, messages>>

ClientStartsRecovery(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status = Nil
    /\ meta_status = STATUS_OPEN
    /\ Len(meta_fragments) > 0
    /\ meta_version < MaxVersion
    /\ LET new_version == meta_version + 1
           last_fragment == meta_fragments[Len(meta_fragments)]
           new_client ==
               [EmptyClient EXCEPT
                   !.view_status = STATUS_IN_RECOVERY,
                   !.view_fragments = meta_fragments,
                   !.view_last_entry = meta_last_entry,
                   !.view_version = new_version,
                   !.status = STATUS_IN_RECOVERY,
                   !.current_fragment = last_fragment.first_entry,
                   !.phase = "fencing"]
       IN /\ meta_status' = STATUS_IN_RECOVERY
          /\ meta_version' = new_version
          /\ clients' = [clients EXCEPT ![cid] = new_client]
          /\ messages' = messages \cup
                 FenceRequests(cid, last_fragment.ensemble, new_version)
    /\ UNCHANGED <<meta_fragments, meta_last_entry,
                    b_entries, b_fenced, b_lac>>

ClientReceivesFencingReadLacResponse(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status = STATUS_IN_RECOVERY
    /\ clients[cid].phase = "fencing"
    /\ \E msg \in messages :
        /\ msg.kind = FenceResponseMessage
        /\ msg.client = cid
        /\ msg.version = clients[cid].view_version
        /\ msg.bookie \in EnsembleFor(
              SendLimit + 1, clients[cid].view_fragments)
        /\ LET client == clients[cid]
               new_fences == client.confirmed_fences \cup {msg.bookie}
               new_lacs ==
                   [client.fence_lacs EXCEPT ![msg.bookie] = msg.lac]
               enough == Cardinality(new_fences) >= CoverageSize
               observed_lac == SetMaximum(
                   {new_lacs[bookie] : bookie \in new_fences})
               new_client ==
                   [client EXCEPT
                       !.confirmed_fences = new_fences,
                       !.fence_lacs = new_lacs,
                       !.last_add_confirmed = IF enough
                                             THEN observed_lac
                                             ELSE @,
                       !.last_add_pushed = IF enough
                                          THEN observed_lac
                                          ELSE @,
                       !.recovery_entry = IF enough
                                         THEN observed_lac + 1
                                         ELSE @,
                       !.phase = IF enough THEN "read_ready" ELSE @]
           IN /\ clients' = [clients EXCEPT ![cid] = new_client]
              /\ messages' =
                     IF enough
                     THEN MessagesWithoutFence(messages, cid,
                                               client.view_version)
                     ELSE messages \ {msg}
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, b_entries, b_fenced, b_lac>>

ClientSendsRecoveryReadRequests(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status = STATUS_IN_RECOVERY
    /\ clients[cid].phase = "read_ready"
    /\ clients[cid].recovery_entry <= SendLimit
    /\ clients[cid].pending = {}
    /\ LET client == clients[cid]
           entry == client.recovery_entry
           fragment == FragmentFor(entry, client.view_fragments)
           new_client ==
               [client EXCEPT
                   !.current_fragment = fragment.first_entry,
                   !.phase = "reading",
                   !.read_positive = {},
                   !.read_negative = {},
                   !.recovery_value = Unknown]
       IN /\ clients' = [clients EXCEPT ![cid] = new_client]
          /\ messages' = messages \cup
                 ReadRequests(cid, entry, fragment.first_entry,
                              fragment.ensemble, client.view_version)
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, b_entries, b_fenced, b_lac>>

ClientReceivesRecoveryReadResponse(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status = STATUS_IN_RECOVERY
    /\ clients[cid].phase = "reading"
    /\ \E msg \in messages :
        /\ msg.kind = ReadResponseMessage
        /\ msg.client = cid
        /\ msg.version = clients[cid].view_version
        /\ msg.entry = clients[cid].recovery_entry
        /\ msg.fragment = clients[cid].current_fragment
        /\ LET client == clients[cid]
               positive == msg.result = OK
               new_positive ==
                   IF positive
                   THEN client.read_positive \cup {msg.bookie}
                   ELSE client.read_positive
               new_negative ==
                   IF positive
                   THEN client.read_negative
                   ELSE client.read_negative \cup {msg.bookie}
               no_entry == Cardinality(new_negative) >= CoverageSize
               new_client ==
                   [client EXCEPT
                       !.read_positive = new_positive,
                       !.read_negative = new_negative,
                       !.recovery_value = IF positive
                                         THEN msg.entry
                                         ELSE IF no_entry
                                              THEN NoSuchEntry
                                              ELSE NeedMoreResponses,
                       !.close_at = IF no_entry THEN msg.entry - 1 ELSE @,
                       !.phase = IF positive
                                 THEN "write_ready"
                                 ELSE IF no_entry
                                      THEN "close_ready"
                                      ELSE @]
           IN /\ clients' = [clients EXCEPT ![cid] = new_client]
              /\ messages' =
                     IF positive \/ no_entry
                     THEN MessagesWithoutRead(messages, cid, msg.entry,
                                              client.view_version)
                     ELSE messages \ {msg}
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, b_entries, b_fenced, b_lac>>

ClientWritesBackEntry(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status = STATUS_IN_RECOVERY
    /\ clients[cid].phase = "write_ready"
    /\ clients[cid].pending = {}
    /\ LET client == clients[cid]
           entry == client.recovery_entry
           fragment == FragmentFor(entry, client.view_fragments)
           ensemble == fragment.ensemble
           new_client ==
               [client EXCEPT
                   !.pending = {entry},
                   !.last_add_pushed = MaxNat(@, entry),
                   !.acknowledgers = [@ EXCEPT ![entry] = {}],
                   !.confirmed = @ \ {entry},
                   !.op_ensemble = [@ EXCEPT ![entry] = ensemble],
                   !.op_fragment = [@ EXCEPT
                                         ![entry] = fragment.first_entry],
                   !.op_recovery = [@ EXCEPT ![entry] = TRUE],
                   !.op_sent = [@ EXCEPT ![entry] = TRUE],
                   !.phase = "writing"]
       IN /\ clients' = [clients EXCEPT ![cid] = new_client]
          /\ messages' = messages \cup
                 AddRequests(cid, entry, ensemble,
                             client.last_add_confirmed, TRUE,
                             fragment.first_entry, client.view_version)
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, b_entries, b_fenced, b_lac>>

RecoveryClientClosesLedger(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status = STATUS_IN_RECOVERY
    /\ CurrentMetadataMatches(clients[cid])
    /\ meta_status = STATUS_IN_RECOVERY
    /\ clients[cid].pending = {}
    /\ \/ clients[cid].phase = "close_ready"
       \/ /\ clients[cid].phase = "read_ready"
          /\ clients[cid].recovery_entry = SendLimit + 1
    /\ meta_version < MaxVersion
    /\ LET client == clients[cid]
           final_entry == IF client.phase = "close_ready"
                          THEN client.close_at
                          ELSE SendLimit
           new_client ==
               [client EXCEPT
                   !.view_status = STATUS_CLOSED,
                   !.view_last_entry = final_entry,
                   !.view_version = meta_version + 1,
                   !.status = STATUS_CLOSED,
                   !.phase = "done",
                   !.close_at = final_entry]
       IN /\ meta_status' = STATUS_CLOSED
          /\ meta_last_entry' = final_entry
          /\ meta_version' = meta_version + 1
          /\ clients' = [clients EXCEPT ![cid] = new_client]
    /\ UNCHANGED <<meta_fragments, b_entries, b_fenced, b_lac, messages>>

BookieHandlesAddRequest(msg, success) ==
    /\ msg \in messages
    /\ msg.kind = AddEntryRequestMessage
    /\ success \in BOOLEAN
    /\ (success => (msg.recovery \/ ~b_fenced[msg.bookie]))
    /\ LET response ==
               [kind     |-> AddEntryResponseMessage,
                client   |-> msg.client,
                bookie   |-> msg.bookie,
                entry    |-> msg.entry,
                success  |-> success,
                fenced   |-> ~msg.recovery /\ b_fenced[msg.bookie],
                recovery |-> msg.recovery,
                fragment |-> msg.fragment,
                version  |-> msg.version]
       IN /\ messages' = (messages \ {msg}) \cup {response}
          /\ b_entries' =
                 IF success
                 THEN [b_entries EXCEPT
                           ![msg.bookie] = @ \cup {msg.entry}]
                 ELSE b_entries
          /\ b_lac' =
                 IF success
                 THEN [b_lac EXCEPT
                           ![msg.bookie] = MaxNat(@, msg.lac)]
                 ELSE b_lac
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, b_fenced, clients>>

BookieHandlesFenceRequest(msg) ==
    /\ msg \in messages
    /\ msg.kind = FenceRequestMessage
    /\ LET response ==
               [kind    |-> FenceResponseMessage,
                client  |-> msg.client,
                bookie  |-> msg.bookie,
                lac     |-> b_lac[msg.bookie],
                version |-> msg.version]
       IN /\ messages' = (messages \ {msg}) \cup {response}
          /\ b_fenced' = [b_fenced EXCEPT ![msg.bookie] = TRUE]
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, b_entries, b_lac, clients>>

BookieHandlesReadRequest(msg) ==
    /\ msg \in messages
    /\ msg.kind = ReadRequestMessage
    /\ LET result ==
               IF msg.entry \in b_entries[msg.bookie]
               THEN OK
               ELSE NoSuchEntry
           response ==
               [kind     |-> ReadResponseMessage,
                client   |-> msg.client,
                bookie   |-> msg.bookie,
                entry    |-> msg.entry,
                result   |-> result,
                fragment |-> msg.fragment,
                version  |-> msg.version]
       IN /\ messages' = (messages \ {msg}) \cup {response}
          /\ b_fenced' = [b_fenced EXCEPT ![msg.bookie] = TRUE]
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, b_entries, b_lac, clients>>

ClientDropsStaleMessage(cid) ==
    /\ cid \in Clients
    /\ \E msg \in messages :
        /\ msg.client = cid
        /\ msg.kind \in {AddEntryResponseMessage,
                          FenceResponseMessage, ReadResponseMessage}
        /\ \/ clients[cid].status \notin
                  {STATUS_OPEN, STATUS_IN_RECOVERY}
           \/ msg.version # clients[cid].view_version
           \/ /\ msg.kind = AddEntryResponseMessage
              /\ \/ msg.entry \notin clients[cid].pending
                 \/ msg.fragment # clients[cid].op_fragment[msg.entry]
           \/ /\ msg.kind = FenceResponseMessage
              /\ clients[cid].phase # "fencing"
           \/ /\ msg.kind = ReadResponseMessage
              /\ \/ clients[cid].phase # "reading"
                 \/ msg.entry # clients[cid].recovery_entry
        /\ messages' = messages \ {msg}
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, b_entries, b_fenced, b_lac, clients>>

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
    \/ \E msg \in messages :
          \E success \in BOOLEAN : BookieHandlesAddRequest(msg, success)
    \/ \E msg \in messages : BookieHandlesFenceRequest(msg)
    \/ \E msg \in messages : BookieHandlesReadRequest(msg)
    \/ \E cid \in Clients : ClientDropsStaleMessage(cid)

Spec == Init /\ [][Next]_vars

TypeOK ==
    /\ Bookies # {}
    /\ Clients # {}
    /\ WriteQuorum \in 1..Cardinality(Bookies)
    /\ AckQuorum \in 1..WriteQuorum
    /\ SendLimit \in Nat
    /\ InflightLimit \in 1..(SendLimit + 1)
    /\ meta_status \in MetadataStatuses
    /\ OrderedFragments(meta_fragments)
    /\ meta_last_entry \in LacValues \cup {Nil}
    /\ meta_version \in Versions
    /\ b_entries \in [Bookies -> SUBSET Entries]
    /\ b_fenced \in [Bookies -> BOOLEAN]
    /\ b_lac \in [Bookies -> LacValues]
    /\ clients \in [Clients -> ClientType]
    /\ messages \in SUBSET MessageType

NoDivergenceBetweenClientAndMetaData ==
    \A cid \in Clients :
        clients[cid].view_version = meta_version =>
            /\ clients[cid].view_status = meta_status
            /\ clients[cid].view_fragments = meta_fragments
            /\ clients[cid].view_last_entry = meta_last_entry

EntryIsReadableFromEveryApplicableQuorum(entry, ensemble) ==
    \A cohort \in Cohorts(ensemble, CoverageSize) :
        \E bookie \in cohort : entry \in b_entries[bookie]

AllAckedEntriesAreReadable ==
    \A cid \in Clients :
        \A entry \in clients[cid].application_acked :
            /\ Len(meta_fragments) > 0
            /\ \/ meta_status # STATUS_CLOSED
               \/ entry <= meta_last_entry
            /\ EntryIsReadableFromEveryApplicableQuorum(
                  entry, EnsembleFor(entry, meta_fragments))

Liveness ==
    <> (\A cid \in Clients :
            clients[cid].status \notin
                {STATUS_OPEN, STATUS_IN_RECOVERY})

\* The A names expose the benchmark action interface.
A1 == InitMetadata
A2 == InitBookies
A3 == InitClients
A4 == InitMessages
A5(c, recovery) == c \in Clients /\ ClientModeIs(clients[c], recovery)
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
A19(include_bookies, exclude_bookies) ==
    \E ensemble \in ValidEnsembles :
        /\ include_bookies \subseteq ensemble
        /\ ensemble \cap exclude_bookies = {}
A20 == \E msg \in messages :
           \E success \in BOOLEAN : BookieHandlesAddRequest(msg, success)
A21 == \E msg \in messages : BookieHandlesFenceRequest(msg)
A22(c, msg, responses) ==
    /\ c \in Clients
    /\ msg \in responses
    /\ msg.kind = ReadResponseMessage
    /\ msg.result = OK
A23(c, msg, responses) ==
    /\ c \in Clients
    /\ msg \in responses
    /\ msg.kind = ReadResponseMessage
    /\ msg.result = NoSuchEntry
A24(c, msg, responses) ==
    /\ c \in Clients
    /\ msg \in responses
    /\ Cardinality({response \in responses :
             response.kind = ReadResponseMessage /\
             response.result = NoSuchEntry}) < CoverageSize
A25(c, is_recovery) ==
    c \in Clients /\ ClientModeIs(clients[c], is_recovery)
A26(cid) == RecoveryClientClosesLedger(cid)
A27(cid) == ClientDropsStaleMessage(cid)
A28(cid) == ClientClosesLedgerFail(cid)
A29(cid) == ClientResendsPendingAddOp(cid)
A30(c, is_recovery) ==
    c \in Clients /\ ClientModeIs(clients[c], is_recovery)
A31(c, entry) == c \in Clients /\ entry \in clients[c].pending
A32(ensemble, include_bookies, exclude_bookies) ==
    /\ ensemble \in ValidEnsembles
    /\ include_bookies \subseteq ensemble
    /\ ensemble \cap exclude_bookies = {}

\* The O names expose the benchmark operator interface.
O1(c, entry_id, bookie) ==
    /\ c \in Clients
    /\ entry_id \in Entries
    /\ bookie \in Bookies
    /\ entry_id \in b_entries[bookie]
O2 == Entries
O3 == EntryPoints
O4 == ValidEnsembles
O5 == FragmentType
O6 == ClientType
O7(ensemble, entry_id) == ensemble
O8 == CoverageSize
O9 == MaxVersion
O10 == MessageType
O11(fragment_id, fragments) == fragments[fragment_id]
O12(entry_id, fragments) == FragmentFor(entry_id, fragments)
O13(c, entry, ensemble, recovery) ==
    AddRequests(c, entry, ensemble, clients[c].last_add_confirmed,
                recovery, FragmentFor(entry, clients[c].view_fragments).first_entry,
                clients[c].view_version)
O14(add_entry_msg, success) ==
    [kind     |-> AddEntryResponseMessage,
     client   |-> add_entry_msg.client,
     bookie   |-> add_entry_msg.bookie,
     entry    |-> add_entry_msg.entry,
     success  |-> success,
     fenced   |-> ~add_entry_msg.recovery /\ b_fenced[add_entry_msg.bookie],
     recovery |-> add_entry_msg.recovery,
     fragment |-> add_entry_msg.fragment,
     version  |-> add_entry_msg.version]
O15(c, ensemble) == FenceRequests(c, ensemble, clients[c].view_version)
O16(msg) == msg.kind = AddEntryRequestMessage
O17(msg) == msg.kind = AddEntryResponseMessage
O18(c, entry_id, ensemble) ==
    /\ c \in Clients
    /\ entry_id \in clients[c].application_acked
    /\ EntryIsReadableFromEveryApplicableQuorum(entry_id, ensemble)
O19(s, cohort_size) == Cohorts(s, cohort_size)
O20(cid) == clients[cid]
O21(confirmed) == AdvanceLac(confirmed, 0)
O22(c, confirmed, lac) == AdvanceLac(confirmed, lac)
O23(op, curr_fragment) == op.fragment = curr_fragment
O24 == AddRequestType
O25 == AddResponseType
O26 == FenceRequestType \cup FenceResponseType
O27(c) == CurrentMetadataMatches(c)
O28(c, msg, responses) ==
    /\ msg \in responses
    /\ msg.client = c
O29(c, op) == c \in Clients /\ op \in clients[c].pending
O30 == ReadRequestType
O31 == ReadResponseType
O32 == ClientStatuses
O33(c, responses) ==
    {response \in responses : response.client = c}
O34 == Liveness
O35(include_bookies, exclude_bookies) ==
    {ensemble \in ValidEnsembles :
        include_bookies \subseteq ensemble /\
        ensemble \cap exclude_bookies = {}}
O36(c, pending_op) ==
    c \in Clients /\ pending_op \in clients[c].pending
O37 == vars
O38 == TypeOK
O39(c, first_entry_id, new_ensemble) ==
    /\ c \in Clients
    /\ first_entry_id \in EntryPoints
    /\ new_ensemble \in ValidEnsembles
    /\ ReplaceFragments(clients[c].view_fragments,
                         first_entry_id, new_ensemble)
          \in BoundedFragmentSequences
O40 == NoDivergenceBetweenClientAndMetaData
O41 == AllAckedEntriesAreReadable

=============================================================================
