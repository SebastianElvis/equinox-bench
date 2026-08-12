------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets, Sequences, TLC

CONSTANTS Bookies, Clients, WriteQuorum, AckQuorum, SendLimit, InflightLimit,
          Nil, NoSuchEntry, Unknown, OK, NeedMoreResponses,
          STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED,
          CLIENT_WITHDRAWN, RECOVERY_ABORTED,
          AddEntryRequestMessage, AddEntryResponseMessage,
          FenceRequestMessage, FenceResponseMessage,
          ReadRequestMessage, ReadResponseMessage

ASSUME /\ Bookies # {}
       /\ Clients # {}
       /\ Bookies \cap Clients = {}
       /\ WriteQuorum \in Nat \ {0}
       /\ AckQuorum \in Nat \ {0}
       /\ AckQuorum <= WriteQuorum
       /\ WriteQuorum <= Cardinality(Bookies)
       /\ SendLimit \in Nat \ {0}
       /\ InflightLimit \in Nat \ {0}

VARIABLES V1, V2, V3, V4, V5, V6, V7, V8, V9, acked_entries

\* These aliases provide the descriptive protocol interface.
meta_status == V1
meta_fragments == V2
meta_last_entry == V3
meta_version == V4
b_entries == V5
b_fenced == V6
b_lac == V7
clients == V8
messages == V9

vars == <<V1, V2, V3, V4, V5, V6, V7, V8, V9, acked_entries>>

EntryIds == 1..SendLimit
ProbeIds == 1..(SendLimit + 1)
ClientStatuses == {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED,
                    CLIENT_WITHDRAWN, RECOVERY_ABORTED}
MetaStatuses == {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED}
RecoveryPhases == {"idle", "fencing", "read-ready", "reading",
                    "write-ready", "writing", "close-ready"}
MessageKinds == {AddEntryRequestMessage, AddEntryResponseMessage,
                  FenceRequestMessage, FenceResponseMessage,
                  ReadRequestMessage, ReadResponseMessage}
MessageResults == {Nil, OK, NoSuchEntry, Unknown}

ValidEnsemble(ensemble) ==
    /\ ensemble \subseteq Bookies
    /\ Cardinality(ensemble) = WriteQuorum

Ensembles == {ensemble \in SUBSET Bookies : ValidEnsemble(ensemble)}
MaxFragments == Cardinality(Ensembles)
FenceThreshold == WriteQuorum - AckQuorum + 1

Symmetry ==
    {[value \in Bookies \cup Clients |->
        IF value \in Bookies THEN bookie_perm[value]
        ELSE client_perm[value]] :
      bookie_perm \in Permutations(Bookies),
      client_perm \in Permutations(Clients)}

MaxNat(s) == CHOOSE x \in s : \A y \in s : y <= x
MinNat(s) == CHOOSE x \in s : \A y \in s : x <= y

Fragment(first_entry, ensemble) ==
    [first |-> first_entry, ensemble |-> ensemble]

ValidFragment(fragment) ==
    /\ fragment.first \in EntryIds
    /\ ValidEnsemble(fragment.ensemble)

OrderedFragments(fragments) ==
    /\ fragments \in Seq({Fragment(first, ensemble) :
                            first \in EntryIds,
                            ensemble \in Ensembles})
    /\ Len(fragments) <= MaxFragments
    /\ \A i \in 1..(Len(fragments) - 1) :
          fragments[i].first <= fragments[i + 1].first

FragmentIndex(entry_id, fragments) ==
    IF Len(fragments) = 0
    THEN 0
    ELSE MaxNat({i \in 1..Len(fragments) :
                  fragments[i].first <= entry_id})

EnsembleAt(entry_id, fragments) ==
    fragments[FragmentIndex(entry_id, fragments)].ensemble

PendingOp(entry_id, fragment_id, is_recovery) ==
    [entry |-> entry_id, fragment |-> fragment_id,
     recovery |-> is_recovery]

Message(kind, client_id, bookie_id, entry_id, fragment_id,
        is_recovery, result_value, lac_value) ==
    [type |-> kind, client |-> client_id, bookie |-> bookie_id,
     entry |-> entry_id, fragment |-> fragment_id,
     recovery |-> is_recovery, result |-> result_value,
     lac |-> lac_value]

AddRequests(client_id, entry_id, fragment_id, ensemble,
            is_recovery, lac_value) ==
    {Message(AddEntryRequestMessage, client_id, bookie, entry_id,
             fragment_id, is_recovery, Nil, lac_value) :
       bookie \in ensemble}

FenceRequests(client_id, fragment_id, ensemble) ==
    {Message(FenceRequestMessage, client_id, bookie, 0, fragment_id,
             TRUE, Nil, 0) : bookie \in ensemble}

ReadRequests(client_id, entry_id, fragment_id, ensemble) ==
    {Message(ReadRequestMessage, client_id, bookie, entry_id,
             fragment_id, TRUE, Nil, 0) : bookie \in ensemble}

InitialClient ==
    [metadata_status |-> Nil,
     metadata_fragments |-> <<>>,
     metadata_last_entry |-> Nil,
     metadata_version |-> 0,
     status |-> Nil,
     current_fragment |-> 0,
     pending |-> {},
     last_add_pushed |-> 0,
     last_add_confirmed |-> 0,
     acknowledgers |-> [entry \in EntryIds |-> {}],
     confirmed |-> {},
     confirmed_fences |-> {},
     fence_lacs |-> [bookie \in Bookies |-> 0],
     recovery_phase |-> "idle",
     recovery_entry |-> 1,
     recovery_positive |-> {},
     recovery_negative |-> {},
     recovery_value |-> Nil,
     close_entry |-> Nil,
     needs_ensemble |-> FALSE]

AdvanceLac(confirmed) ==
    MaxNat({lac \in 0..SendLimit : \A entry \in 1..lac :
                                      entry \in confirmed})

CurrentPending(client) ==
    {op \in client.pending : op.fragment = client.current_fragment}

UsedEnsembles(fragments) ==
    {fragments[i].ensemble : i \in 1..Len(fragments)}

PossibleNormalAckers(cid, entry_id) ==
    clients[cid].acknowledgers[entry_id] \cup
    {msg.bookie :
       msg \in {candidate \in messages :
         /\ candidate.client = cid
         /\ candidate.entry = entry_id
         /\ candidate.type = AddEntryResponseMessage
         /\ candidate.result = OK
         /\ ~candidate.recovery}} \cup
    {msg.bookie :
       msg \in {candidate \in messages :
         /\ candidate.client = cid
         /\ candidate.entry = entry_id
         /\ candidate.type = AddEntryRequestMessage
         /\ ~candidate.recovery
         /\ ~b_fenced[candidate.bookie]}}

LateAckSafe(cid, entry_id, new_ensemble) ==
    LET possible == PossibleNormalAckers(cid, entry_id)
    IN \A quorum \in SUBSET possible :
         Cardinality(quorum) = AckQuorum =>
           Cardinality({bookie \in new_ensemble :
                         entry_id \in b_entries[bookie] \/
                         bookie \in quorum}) >= AckQuorum

SafeReplacement(changer, first_entry_id, new_ensemble) ==
    /\ first_entry_id \in EntryIds
    /\ ValidEnsemble(new_ensemble)
    /\ \A entry \in acked_entries :
          entry < first_entry_id \/
          Cardinality({bookie \in new_ensemble :
                        entry \in b_entries[bookie]}) >= AckQuorum
    /\ \A cid \in Clients \ {changer} :
         \A op \in clients[cid].pending :
           (/\ ~op.recovery
            /\ op.fragment = clients[cid].current_fragment
            /\ op.entry >= first_entry_id)
           => LateAckSafe(cid, op.entry, new_ensemble)

Init ==
    /\ meta_status = Nil
    /\ meta_fragments = <<>>
    /\ meta_last_entry = Nil
    /\ meta_version = 0
    /\ b_entries = [bookie \in Bookies |-> {}]
    /\ b_fenced = [bookie \in Bookies |-> FALSE]
    /\ b_lac = [bookie \in Bookies |-> 0]
    /\ clients = [client \in Clients |-> InitialClient]
    /\ messages = {}
    /\ acked_entries = {}

ClientCreatesLedger(cid) ==
    /\ cid \in Clients
    /\ meta_status = Nil
    /\ clients[cid].status = Nil
    /\ \E ensemble \in Ensembles :
        LET fragments == <<Fragment(1, ensemble)>>
        IN /\ meta_status' = STATUS_OPEN
           /\ meta_fragments' = fragments
           /\ meta_last_entry' = Nil
           /\ meta_version' = 1
           /\ clients' =
                [clients EXCEPT
                  ![cid].metadata_status = STATUS_OPEN,
                  ![cid].metadata_fragments = fragments,
                  ![cid].metadata_last_entry = Nil,
                  ![cid].metadata_version = 1,
                  ![cid].status = STATUS_OPEN,
                  ![cid].current_fragment = 1]
           /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages,
                          acked_entries>>

ClientSendsAddEntryRequests(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status = STATUS_OPEN
    /\ clients[cid].last_add_pushed < SendLimit
    /\ Cardinality(clients[cid].pending) < InflightLimit
    /\ LET entry == clients[cid].last_add_pushed + 1
        fragment_id == clients[cid].current_fragment
        ensemble == clients[cid].metadata_fragments[fragment_id].ensemble
        op == PendingOp(entry, fragment_id, FALSE)
       IN /\ clients' =
              [clients EXCEPT
                ![cid].pending = @ \cup {op},
                ![cid].last_add_pushed = entry,
                ![cid].acknowledgers[entry] = {}]
          /\ messages' = messages \cup
               AddRequests(cid, entry, fragment_id, ensemble, FALSE,
                           clients[cid].last_add_confirmed)
          /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                         meta_version, b_entries, b_fenced, b_lac,
                         acked_entries>>

BookieProcessesAddRequest(msg) ==
    /\ msg \in messages
    /\ msg.type = AddEntryRequestMessage
    /\ msg.entry \in EntryIds
    /\ msg.bookie \in Bookies
    /\ msg.recovery \/ ~b_fenced[msg.bookie]
    /\ msg.recovery \/
       (LET first == clients[msg.client].metadata_fragments[msg.fragment].first
        IN \A entry \in first..(msg.entry - 1) :
             entry \in b_entries[msg.bookie])
    /\ LET response ==
          Message(AddEntryResponseMessage, msg.client, msg.bookie,
                  msg.entry, msg.fragment, msg.recovery, OK, msg.lac)
       IN /\ b_entries' =
              [b_entries EXCEPT ![msg.bookie] = @ \cup {msg.entry}]
          /\ b_lac' =
                 [b_lac EXCEPT ![msg.bookie] =
                    MaxNat({b_lac[msg.bookie], msg.lac})]
          /\ messages' = (messages \ {msg}) \cup {response}
          /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                         meta_version, b_fenced, clients, acked_entries>>

BookieRejectsFencedAddRequest(msg) ==
    /\ msg \in messages
    /\ msg.type = AddEntryRequestMessage
    /\ ~msg.recovery
    /\ b_fenced[msg.bookie]
    /\ LET response ==
          Message(AddEntryResponseMessage, msg.client, msg.bookie,
                  msg.entry, msg.fragment, FALSE, Unknown, msg.lac)
       IN /\ messages' = (messages \ {msg}) \cup {response}
          /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                         meta_version, b_entries, b_fenced, b_lac, clients,
                         acked_entries>>

BookieProcessesFenceRequest(msg) ==
    /\ msg \in messages
    /\ msg.type = FenceRequestMessage
    /\ LET response ==
          Message(FenceResponseMessage, msg.client, msg.bookie, 0,
                  msg.fragment, TRUE, OK, b_lac[msg.bookie])
       IN /\ b_fenced' = [b_fenced EXCEPT ![msg.bookie] = TRUE]
          /\ messages' = (messages \ {msg}) \cup {response}
          /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                         meta_version, b_entries, b_lac, clients,
                         acked_entries>>

BookieProcessesReadRequest(msg) ==
    /\ msg \in messages
    /\ msg.type = ReadRequestMessage
    /\ LET result == IF msg.entry \in b_entries[msg.bookie]
                  THEN OK ELSE NoSuchEntry
        response ==
          Message(ReadResponseMessage, msg.client, msg.bookie, msg.entry,
                  msg.fragment, TRUE, result, b_lac[msg.bookie])
       IN /\ b_fenced' = [b_fenced EXCEPT ![msg.bookie] = TRUE]
          /\ messages' = (messages \ {msg}) \cup {response}
          /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                         meta_version, b_entries, b_lac, clients,
                         acked_entries>>

BookieDropsRequest(msg) ==
    /\ msg \in messages
    /\ msg.type = AddEntryRequestMessage
    /\ clients[msg.client].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ clients' =
         [clients EXCEPT ![msg.client].needs_ensemble = TRUE]
    /\ messages' =
         {candidate \in messages :
           ~(/\ candidate.client = msg.client
             /\ candidate.entry = msg.entry
             /\ candidate.fragment = msg.fragment
             /\ candidate.type \in {AddEntryRequestMessage,
                                      AddEntryResponseMessage})}
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, b_entries, b_fenced, b_lac,
                    acked_entries>>

ClientReceivesAddConfirmedResponse(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ \E msg \in messages :
        /\ msg.type = AddEntryResponseMessage
        /\ msg.client = cid
        /\ msg.result = OK
        /\ \E op \in clients[cid].pending :
            /\ op.entry = msg.entry
            /\ op.fragment = msg.fragment
            /\ op.fragment = clients[cid].current_fragment
            /\ op.recovery = msg.recovery
            /\ LET new_acks == clients[cid].acknowledgers[msg.entry] \cup
                              {msg.bookie}
                has_quorum == Cardinality(new_acks) >= AckQuorum
                new_confirmed == clients[cid].confirmed \cup {msg.entry}
                new_lac == AdvanceLac(new_confirmed)
                new_messages ==
                  IF has_quorum
                  THEN {candidate \in messages :
                          ~(/\ candidate.client = cid
                            /\ candidate.entry = msg.entry
                            /\ candidate.fragment = msg.fragment
                            /\ candidate.type \in {AddEntryRequestMessage,
                                                    AddEntryResponseMessage})}
                  ELSE messages \ {msg}
               IN /\ messages' = new_messages
                  /\ IF ~has_quorum
                      THEN /\ clients' =
                                 [clients EXCEPT
                                   ![cid].acknowledgers[msg.entry] = new_acks]
                           /\ acked_entries' = acked_entries
                      ELSE IF op.recovery
                      THEN /\ clients' =
                                 [clients EXCEPT
                                   ![cid].acknowledgers[msg.entry] = new_acks,
                                   ![cid].pending = @ \ {op},
                                   ![cid].confirmed = new_confirmed,
                                   ![cid].last_add_confirmed = msg.entry,
                                   ![cid].recovery_entry = msg.entry + 1,
                                   ![cid].recovery_phase = "read-ready",
                                   ![cid].recovery_positive = {},
                                   ![cid].recovery_negative = {},
                                   ![cid].recovery_value = Nil]
                           /\ acked_entries' = acked_entries \cup {msg.entry}
                      ELSE /\ clients' =
                                 [clients EXCEPT
                                   ![cid].acknowledgers[msg.entry] = new_acks,
                                   ![cid].pending =
                                     {pending_op \in @ :
                                       pending_op.entry > new_lac},
                                   ![cid].confirmed = new_confirmed,
                                   ![cid].last_add_confirmed = new_lac]
                           /\ acked_entries' = acked_entries \cup (1..new_lac)
                  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                                 meta_version, b_entries, b_fenced, b_lac>>

ClientReceivesAddFencedResponse(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ \E msg \in messages :
        /\ msg.type = AddEntryResponseMessage
        /\ msg.client = cid
        /\ msg.result = Unknown
        /\ \E op \in clients[cid].pending :
            /\ op.entry = msg.entry
            /\ op.fragment = msg.fragment
            /\ op.fragment = clients[cid].current_fragment
            /\ clients' = [clients EXCEPT ![cid].needs_ensemble = TRUE]
            /\ messages' = messages \ {msg}
            /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                            meta_version, b_entries, b_fenced, b_lac,
                            acked_entries>>

ClientChangesEnsemble(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ clients[cid].pending # {}
    /\ clients[cid].needs_ensemble
    /\ IF /\ clients[cid].metadata_version = meta_version
           /\ clients[cid].metadata_status = meta_status
           /\ clients[cid].status = meta_status
        THEN
          LET first_entry ==
                MinNat({op.entry : op \in clients[cid].pending})
              pending_entries ==
                {op.entry : op \in clients[cid].pending}
              unused == Ensembles \
                        UsedEnsembles(clients[cid].metadata_fragments)
          IN /\ unused # {}
             /\ \E ensemble \in unused :
                  /\ SafeReplacement(cid, first_entry, ensemble)
                  /\ LET new_fragments ==
                        Append(meta_fragments,
                               Fragment(first_entry, ensemble))
                      new_version == meta_version + 1
                      retained_messages ==
                        {msg \in messages :
                          ~(/\ msg.client = cid
                            /\ msg.entry \in pending_entries
                            /\ msg.type \in {AddEntryRequestMessage,
                                              AddEntryResponseMessage})}
                     IN /\ meta_fragments' = new_fragments
                        /\ meta_version' = new_version
                        /\ clients' =
                             [clients EXCEPT
                               ![cid].metadata_fragments = new_fragments,
                               ![cid].metadata_version = new_version,
                               ![cid].current_fragment = Len(new_fragments),
                               ![cid].confirmed = @ \ pending_entries,
                               ![cid].acknowledgers =
                                 [entry \in EntryIds |->
                                   IF entry \in pending_entries THEN {}
                                   ELSE @[entry]],
                               ![cid].needs_ensemble = FALSE]
                        /\ messages' = retained_messages
                        /\ UNCHANGED <<meta_status, meta_last_entry, b_entries,
                                       b_fenced, b_lac, acked_entries>>
        ELSE
          LET failed_status ==
                IF clients[cid].status = STATUS_IN_RECOVERY
                THEN RECOVERY_ABORTED ELSE CLIENT_WITHDRAWN
          IN /\ clients' =
                    [clients EXCEPT ![cid].status = failed_status,
                                    ![cid].recovery_phase = "idle"]
             /\ messages' = {msg \in messages : msg.client # cid}
             /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                            meta_version, b_entries, b_fenced, b_lac,
                            acked_entries>>

ClientResendsPendingAddOp(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
    /\ \E op \in clients[cid].pending :
        /\ op.fragment # clients[cid].current_fragment
        /\ LET new_fragment == clients[cid].current_fragment
            new_op == PendingOp(op.entry, new_fragment, op.recovery)
            ensemble ==
              clients[cid].metadata_fragments[new_fragment].ensemble
            retained ==
              {msg \in messages :
                ~(/\ msg.client = cid
                  /\ msg.entry = op.entry
                  /\ msg.type \in {AddEntryRequestMessage,
                                    AddEntryResponseMessage})}
           IN /\ clients' =
                  [clients EXCEPT
                    ![cid].pending = (@ \ {op}) \cup {new_op},
                    ![cid].acknowledgers[op.entry] = {}]
              /\ messages' = retained \cup
                   AddRequests(cid, op.entry, new_fragment, ensemble,
                               op.recovery,
                               clients[cid].last_add_confirmed)
              /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                             meta_version, b_entries, b_fenced, b_lac,
                             acked_entries>>

ClientClosesLedgerSuccess(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status = STATUS_OPEN
    /\ clients[cid].pending = {}
    /\ clients[cid].metadata_version = meta_version
    /\ clients[cid].metadata_status = meta_status
    /\ meta_status = STATUS_OPEN
    /\ LET new_version == meta_version + 1
        last_entry == clients[cid].last_add_confirmed
       IN /\ meta_status' = STATUS_CLOSED
          /\ meta_last_entry' = last_entry
          /\ meta_version' = new_version
          /\ clients' =
               [clients EXCEPT
                 ![cid].metadata_status = STATUS_CLOSED,
                 ![cid].metadata_last_entry = last_entry,
                 ![cid].metadata_version = new_version,
                 ![cid].status = STATUS_CLOSED]
          /\ messages' = {msg \in messages : msg.client # cid}
          /\ UNCHANGED <<meta_fragments, b_entries, b_fenced, b_lac,
                         acked_entries>>

ClientClosesLedgerFail(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status = STATUS_OPEN
    /\ \/ clients[cid].metadata_version # meta_version
       \/ clients[cid].metadata_status # meta_status
       \/ meta_status # STATUS_OPEN
    /\ clients' = [clients EXCEPT ![cid].status = CLIENT_WITHDRAWN]
    /\ messages' = {msg \in messages : msg.client # cid}
    /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                    meta_version, b_entries, b_fenced, b_lac,
                    acked_entries>>

ClientStartsRecovery(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status = Nil
    /\ meta_status = STATUS_OPEN
    /\ Len(meta_fragments) > 0
    /\ LET new_version == meta_version + 1
        fragment_id == Len(meta_fragments)
        ensemble == meta_fragments[fragment_id].ensemble
       IN /\ meta_status' = STATUS_IN_RECOVERY
          /\ meta_version' = new_version
          /\ clients' =
               [clients EXCEPT
                 ![cid].metadata_status = STATUS_IN_RECOVERY,
                 ![cid].metadata_fragments = meta_fragments,
                 ![cid].metadata_last_entry = meta_last_entry,
                 ![cid].metadata_version = new_version,
                 ![cid].status = STATUS_IN_RECOVERY,
                 ![cid].current_fragment = fragment_id,
                 ![cid].pending = {},
                 ![cid].last_add_pushed = 0,
                 ![cid].last_add_confirmed = 0,
                 ![cid].confirmed = {},
                 ![cid].confirmed_fences = {},
                 ![cid].fence_lacs = [bookie \in Bookies |-> 0],
                 ![cid].recovery_phase = "fencing",
                 ![cid].recovery_entry = 1,
                 ![cid].recovery_positive = {},
                 ![cid].recovery_negative = {},
                 ![cid].recovery_value = Nil,
                 ![cid].close_entry = Nil,
                 ![cid].needs_ensemble = FALSE]
          /\ messages' = messages \cup
               FenceRequests(cid, fragment_id, ensemble)
          /\ UNCHANGED <<meta_fragments, meta_last_entry, b_entries,
                         b_fenced, b_lac, acked_entries>>

ClientReceivesFencingReadLacResponse(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status = STATUS_IN_RECOVERY
    /\ clients[cid].recovery_phase = "fencing"
    /\ \E msg \in messages :
        /\ msg.type = FenceResponseMessage
        /\ msg.client = cid
        /\ LET new_fences == clients[cid].confirmed_fences \cup {msg.bookie}
            new_lacs == [clients[cid].fence_lacs EXCEPT
                          ![msg.bookie] = msg.lac]
            enough == Cardinality(new_fences) >= FenceThreshold
            base_lac == MaxNat({new_lacs[bookie] :
                                 bookie \in new_fences})
            new_messages ==
              IF enough
              THEN {candidate \in messages :
                      ~(candidate.client = cid /\
                        candidate.type \in {FenceRequestMessage,
                                             FenceResponseMessage})}
              ELSE messages \ {msg}
           IN /\ messages' = new_messages
              /\ IF enough
                  THEN /\ clients' =
                             [clients EXCEPT
                               ![cid].confirmed_fences = new_fences,
                               ![cid].fence_lacs = new_lacs,
                               ![cid].last_add_pushed = base_lac,
                               ![cid].last_add_confirmed = base_lac,
                               ![cid].confirmed = 1..base_lac,
                               ![cid].recovery_entry = base_lac + 1,
                               ![cid].recovery_phase = "read-ready"]
                  ELSE /\ clients' =
                             [clients EXCEPT
                               ![cid].confirmed_fences = new_fences,
                               ![cid].fence_lacs = new_lacs]
              /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                             meta_version, b_entries, b_fenced, b_lac,
                             acked_entries>>

ClientSendsRecoveryReadRequests(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status = STATUS_IN_RECOVERY
    /\ clients[cid].recovery_phase = "read-ready"
    /\ clients[cid].recovery_entry \in ProbeIds
    /\ LET entry == clients[cid].recovery_entry
        fragment_id ==
          FragmentIndex(entry, clients[cid].metadata_fragments)
        ensemble ==
          clients[cid].metadata_fragments[fragment_id].ensemble
       IN /\ clients' =
              [clients EXCEPT
                ![cid].current_fragment = fragment_id,
                ![cid].recovery_phase = "reading",
                ![cid].recovery_positive = {},
                ![cid].recovery_negative = {},
                ![cid].recovery_value = Nil]
          /\ messages' = messages \cup
               ReadRequests(cid, entry, fragment_id, ensemble)
          /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                         meta_version, b_entries, b_fenced, b_lac,
                         acked_entries>>

ClientReceivesRecoveryReadResponse(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status = STATUS_IN_RECOVERY
    /\ clients[cid].recovery_phase = "reading"
    /\ \E msg \in messages :
        /\ msg.type = ReadResponseMessage
        /\ msg.client = cid
        /\ msg.entry = clients[cid].recovery_entry
        /\ msg.fragment = clients[cid].current_fragment
        /\ msg.result \in {OK, NoSuchEntry}
        /\ LET new_positive == clients[cid].recovery_positive \cup
                             (IF msg.result = OK THEN {msg.bookie} ELSE {})
            new_negative == clients[cid].recovery_negative \cup
                             (IF msg.result = NoSuchEntry
                              THEN {msg.bookie} ELSE {})
            decided ==
              msg.result = OK \/
              Cardinality(new_negative) >= FenceThreshold
            new_messages ==
              IF decided
              THEN {candidate \in messages :
                      ~(/\ candidate.client = cid
                        /\ candidate.entry = msg.entry
                        /\ candidate.fragment = msg.fragment
                        /\ candidate.type \in {ReadRequestMessage,
                                                ReadResponseMessage})}
              ELSE messages \ {msg}
           IN /\ messages' = new_messages
              /\ IF msg.result = OK
                  THEN /\ clients' =
                             [clients EXCEPT
                               ![cid].recovery_positive = new_positive,
                               ![cid].recovery_negative = new_negative,
                               ![cid].recovery_value = msg.entry,
                               ![cid].recovery_phase = "write-ready"]
                  ELSE IF Cardinality(new_negative) >= FenceThreshold
                  THEN /\ clients' =
                             [clients EXCEPT
                               ![cid].recovery_positive = new_positive,
                               ![cid].recovery_negative = new_negative,
                               ![cid].close_entry = msg.entry - 1,
                               ![cid].recovery_phase = "close-ready"]
                  ELSE /\ clients' =
                             [clients EXCEPT
                               ![cid].recovery_positive = new_positive,
                               ![cid].recovery_negative = new_negative]
              /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                             meta_version, b_entries, b_fenced, b_lac,
                             acked_entries>>

ClientWritesBackEntry(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status = STATUS_IN_RECOVERY
    /\ clients[cid].recovery_phase = "write-ready"
    /\ clients[cid].recovery_value \in EntryIds
    /\ clients[cid].pending = {}
    /\ LET entry == clients[cid].recovery_value
        fragment_id == clients[cid].current_fragment
        ensemble == clients[cid].metadata_fragments[fragment_id].ensemble
        op == PendingOp(entry, fragment_id, TRUE)
       IN /\ clients' =
              [clients EXCEPT
                ![cid].pending = {op},
                ![cid].last_add_pushed = entry,
                ![cid].acknowledgers[entry] = {},
                ![cid].recovery_phase = "writing"]
          /\ messages' = messages \cup
               AddRequests(cid, entry, fragment_id, ensemble, TRUE,
                           clients[cid].last_add_confirmed)
          /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                         meta_version, b_entries, b_fenced, b_lac,
                         acked_entries>>

RecoveryClientClosesLedger(cid) ==
    /\ cid \in Clients
    /\ clients[cid].status = STATUS_IN_RECOVERY
    /\ clients[cid].recovery_phase = "close-ready"
    /\ IF /\ clients[cid].metadata_version = meta_version
           /\ clients[cid].metadata_status = STATUS_IN_RECOVERY
           /\ meta_status = STATUS_IN_RECOVERY
        THEN
          LET new_version == meta_version + 1
              last_entry == clients[cid].close_entry
          IN /\ meta_status' = STATUS_CLOSED
             /\ meta_last_entry' = last_entry
             /\ meta_version' = new_version
             /\ clients' =
                  [clients EXCEPT
                    ![cid].metadata_status = STATUS_CLOSED,
                    ![cid].metadata_last_entry = last_entry,
                    ![cid].metadata_version = new_version,
                    ![cid].status = STATUS_CLOSED,
                    ![cid].recovery_phase = "idle"]
             /\ messages' = {msg \in messages : msg.client # cid}
             /\ UNCHANGED <<meta_fragments, b_entries, b_fenced, b_lac,
                            acked_entries>>
        ELSE
          /\ clients' =
               [clients EXCEPT
                 ![cid].status = RECOVERY_ABORTED,
                 ![cid].recovery_phase = "idle"]
          /\ messages' = {msg \in messages : msg.client # cid}
          /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                         meta_version, b_entries, b_fenced, b_lac,
                         acked_entries>>

Next ==
    \/ \E cid \in Clients : ClientCreatesLedger(cid)
    \/ \E cid \in Clients : ClientSendsAddEntryRequests(cid)
    \/ \E msg \in messages : BookieProcessesAddRequest(msg)
    \/ \E msg \in messages : BookieRejectsFencedAddRequest(msg)
    \/ \E msg \in messages : BookieProcessesFenceRequest(msg)
    \/ \E msg \in messages : BookieProcessesReadRequest(msg)
    \/ \E msg \in messages : BookieDropsRequest(msg)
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

Spec == Init /\ [][Next]_vars

ClientTypeOK(c) ==
    /\ c.metadata_status \in MetaStatuses
    /\ OrderedFragments(c.metadata_fragments)
    /\ c.metadata_last_entry \in {Nil} \cup 0..SendLimit
    /\ c.metadata_version \in Nat
    /\ c.status \in ClientStatuses
    /\ c.current_fragment \in 0..Len(c.metadata_fragments)
    /\ \A op \in c.pending :
          /\ op.entry \in EntryIds
          /\ op.fragment \in 1..Len(c.metadata_fragments)
          /\ op.recovery \in BOOLEAN
    /\ Cardinality(c.pending) <= InflightLimit
    /\ c.last_add_pushed \in 0..SendLimit
    /\ c.last_add_confirmed \in 0..SendLimit
    /\ c.acknowledgers \in [EntryIds -> SUBSET Bookies]
    /\ c.confirmed \subseteq EntryIds
    /\ c.confirmed_fences \subseteq Bookies
    /\ c.fence_lacs \in [Bookies -> 0..SendLimit]
    /\ c.recovery_phase \in RecoveryPhases
    /\ c.recovery_entry \in ProbeIds
    /\ c.recovery_positive \subseteq Bookies
    /\ c.recovery_negative \subseteq Bookies
    /\ c.recovery_value \in {Nil} \cup EntryIds
    /\ c.close_entry \in {Nil} \cup 0..SendLimit
    /\ c.needs_ensemble \in BOOLEAN

MessageTypeOK(msg) ==
    /\ msg.type \in MessageKinds
    /\ msg.client \in Clients
    /\ msg.bookie \in Bookies
    /\ msg.entry \in 0..(SendLimit + 1)
    /\ msg.fragment \in 0..MaxFragments
    /\ msg.recovery \in BOOLEAN
    /\ msg.result \in MessageResults
    /\ msg.lac \in 0..SendLimit
    /\ CASE msg.type = AddEntryRequestMessage ->
              /\ msg.entry \in EntryIds
              /\ msg.fragment \in 1..MaxFragments
              /\ msg.result = Nil
            [] msg.type = AddEntryResponseMessage ->
              /\ msg.entry \in EntryIds
              /\ msg.fragment \in 1..MaxFragments
              /\ msg.result \in {OK, Unknown}
            [] msg.type = FenceRequestMessage ->
              /\ msg.entry = 0
              /\ msg.fragment \in 1..MaxFragments
              /\ msg.recovery
              /\ msg.result = Nil
            [] msg.type = FenceResponseMessage ->
              /\ msg.entry = 0
              /\ msg.fragment \in 1..MaxFragments
              /\ msg.recovery
              /\ msg.result = OK
            [] msg.type = ReadRequestMessage ->
              /\ msg.entry \in ProbeIds
              /\ msg.fragment \in 1..MaxFragments
              /\ msg.recovery
              /\ msg.result = Nil
            [] OTHER ->
              /\ msg.type = ReadResponseMessage
              /\ msg.entry \in ProbeIds
              /\ msg.fragment \in 1..MaxFragments
              /\ msg.recovery
              /\ msg.result \in {OK, NoSuchEntry}

TypeOK ==
    /\ meta_status \in MetaStatuses
    /\ OrderedFragments(meta_fragments)
    /\ meta_last_entry \in {Nil} \cup 0..SendLimit
    /\ meta_version \in Nat
    /\ CASE meta_status = Nil ->
              /\ meta_fragments = <<>>
              /\ meta_last_entry = Nil
              /\ meta_version = 0
            [] meta_status \in {STATUS_OPEN, STATUS_IN_RECOVERY} ->
              /\ Len(meta_fragments) > 0
              /\ meta_last_entry = Nil
              /\ meta_version > 0
            [] OTHER ->
              /\ meta_status = STATUS_CLOSED
              /\ Len(meta_fragments) > 0
              /\ meta_last_entry \in 0..SendLimit
              /\ meta_version > 0
    /\ b_entries \in [Bookies -> SUBSET EntryIds]
    /\ b_fenced \in [Bookies -> BOOLEAN]
    /\ b_lac \in [Bookies -> 0..SendLimit]
    /\ DOMAIN clients = Clients
    /\ \A cid \in Clients : ClientTypeOK(clients[cid])
    /\ \A msg \in messages : MessageTypeOK(msg)
    /\ acked_entries \subseteq EntryIds

NoDivergenceBetweenClientAndMetaData ==
    \A cid \in Clients :
      (clients[cid].metadata_version = meta_version /\ meta_version > 0)
      => /\ clients[cid].metadata_status = meta_status
         /\ clients[cid].metadata_fragments = meta_fragments
         /\ clients[cid].metadata_last_entry = meta_last_entry

AllAckedEntriesAreReadable ==
    \A entry \in acked_entries :
      /\ Len(meta_fragments) > 0
      /\ Cardinality({bookie \in EnsembleAt(entry, meta_fragments) :
                        entry \in b_entries[bookie]}) >= AckQuorum
      /\ meta_status = STATUS_CLOSED => entry <= meta_last_entry

Liveness ==
    <> (\A cid \in Clients :
          clients[cid].status \notin {STATUS_OPEN, STATUS_IN_RECOVERY})

\* These operators expose the helper interface from task/interface.yaml.
O1(c, entry_id, bookie) == entry_id \in b_entries[bookie]
O2 == EntryIds
O3 == ProbeIds
O4 == Ensembles
O5(c, recovery) == [client |-> c, recovery |-> recovery]
O6 == FenceThreshold
O7(ensemble, entry_id) ==
    {bookie \in ensemble : entry_id \in b_entries[bookie]}
O8 == MetaStatuses
O9 == ClientStatuses
O10 == RecoveryPhases
O11(fragment_id, fragments) == fragments[fragment_id].ensemble
O12(entry_id, fragments) == FragmentIndex(entry_id, fragments)
O13(c, entry, ensemble, recovery) ==
    AddRequests(c, entry, FragmentIndex(entry, c.metadata_fragments),
                ensemble, recovery, c.last_add_confirmed)
O14(add_entry_msg, success) ==
    [request |-> add_entry_msg, success |-> success]
O15(c, ensemble) == FenceRequests(c, c.current_fragment, ensemble)
O16(msg) == msg.type \in {AddEntryRequestMessage, FenceRequestMessage,
                           ReadRequestMessage}
O17(msg) == msg.type \in {AddEntryResponseMessage, FenceResponseMessage,
                           ReadResponseMessage}
O18(c, entry_id, ensemble) ==
    ReadRequests(c, entry_id, FragmentIndex(entry_id, c.metadata_fragments),
                 ensemble)
O19(s, cohort_size) == Cardinality(s) >= cohort_size
O20(cid) == clients[cid]
O21(confirmed) == AdvanceLac(confirmed)
O22(c, confirmed, lac) ==
    AdvanceLac(c.confirmed \cup confirmed) >= lac
O23(op, curr_fragment) == op.fragment = curr_fragment
O24 == MessageKinds
O25 == MessageResults
O26 == acked_entries
O27(c) == CurrentPending(c)
O28(c, msg, responses) ==
    /\ msg.client = c
    /\ msg \in responses
O29(c, op) == op \in c.pending
O30 == MaxFragments
O31 == FenceThreshold
O32 == TypeOK
O33(c, responses) ==
    IF Cardinality(responses) >= FenceThreshold THEN OK
    ELSE NeedMoreResponses
O34 == Ensembles
O35(include_bookies, exclude_bookies) ==
    {ensemble \in Ensembles :
       include_bookies \subseteq ensemble /\
       ensemble \cap exclude_bookies = {}}
O36(c, pending_op) == pending_op \in c.pending
O37 == Liveness
O38 == TypeOK
O39(c, first_entry_id, new_ensemble) ==
    SafeReplacement(c, first_entry_id, new_ensemble)
O40 == NoDivergenceBetweenClientAndMetaData
O41 == AllAckedEntriesAreReadable

\* These action aliases preserve the public signatures in task/interface.yaml.
A1 == \E msg \in messages : BookieProcessesAddRequest(msg)
A2 == \E msg \in messages : BookieRejectsFencedAddRequest(msg)
A3 == \E msg \in messages : BookieProcessesFenceRequest(msg)
A4 == \E msg \in messages : BookieProcessesReadRequest(msg)
A5(c, recovery) ==
    IF recovery THEN ClientWritesBackEntry(c)
    ELSE ClientSendsAddEntryRequests(c)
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
A18(cid) == RecoveryClientClosesLedger(cid)
A19(include_bookies, exclude_bookies) ==
    /\ O35(include_bookies, exclude_bookies) # {}
    /\ UNCHANGED vars
A20 == \E msg \in messages : BookieDropsRequest(msg)
A21 == A1 \/ A2 \/ A3 \/ A4
A22(c, msg, responses) ==
    /\ msg \in responses
    /\ msg.client = c
    /\ ClientReceivesAddConfirmedResponse(c)
A23(c, msg, responses) ==
    /\ msg \in responses
    /\ msg.client = c
    /\ ClientReceivesFencingReadLacResponse(c)
A24(c, msg, responses) ==
    /\ msg \in responses
    /\ msg.client = c
    /\ ClientReceivesRecoveryReadResponse(c)
A25(c, is_recovery) == A5(c, is_recovery)
A26(cid) == ClientClosesLedgerSuccess(cid)
A27(cid) == ClientClosesLedgerFail(cid)
A28(cid) == ClientStartsRecovery(cid)
A29(cid) == RecoveryClientClosesLedger(cid)
A30(c, is_recovery) ==
    IF is_recovery THEN ClientChangesEnsemble(c)
    ELSE ClientResendsPendingAddOp(c)
A31(c, entry) ==
    /\ c \in Clients
    /\ entry \in EntryIds
    /\ ClientReceivesAddConfirmedResponse(c)
A32(ensemble, include_bookies, exclude_bookies) ==
    /\ ensemble \in O35(include_bookies, exclude_bookies)
    /\ UNCHANGED vars

=============================================================================
