------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, FiniteSets, Sequences

CONSTANTS Bookies, Clients, WriteQuorum, AckQuorum, SendLimit, InflightLimit,
          Nil, NoSuchEntry, Unknown, OK, NeedMoreResponses,
          STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED,
          CLIENT_WITHDRAWN, RECOVERY_ABORTED,
          AddEntryRequestMessage, AddEntryResponseMessage,
          FenceRequestMessage, FenceResponseMessage,
          ReadRequestMessage, ReadResponseMessage

VARIABLES meta_status, meta_fragments, meta_last_entry, meta_version,
          b_entries, b_fenced, b_lac, clients, messages,
          V1, V2, V3, V4, V5, V6, V7, V8, V9

vars == <<meta_status, meta_fragments, meta_last_entry, meta_version,
          b_entries, b_fenced, b_lac, clients, messages,
          V1, V2, V3, V4, V5, V6, V7, V8, V9>>

SemanticVars == <<meta_status, meta_fragments, meta_last_entry, meta_version,
                  b_entries, b_fenced, b_lac, clients, messages>>

EntryIds == 1..SendLimit

StatusValues == {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED,
                 CLIENT_WITHDRAWN, RECOVERY_ABORTED}

RequestKinds == {AddEntryRequestMessage, FenceRequestMessage,
                 ReadRequestMessage}

ResponseKinds == {AddEntryResponseMessage, FenceResponseMessage,
                  ReadResponseMessage}

MessageKinds == RequestKinds \cup ResponseKinds

ValidEnsembles == {ensemble \in SUBSET Bookies :
                     Cardinality(ensemble) = WriteQuorum}

FenceQuorum == WriteQuorum - AckQuorum + 1

Assumptions ==
  /\ Bookies # {}
  /\ Clients # {}
  /\ 1 <= AckQuorum
  /\ AckQuorum <= WriteQuorum
  /\ WriteQuorum <= Cardinality(Bookies)
  /\ 1 <= SendLimit
  /\ 1 <= InflightLimit

MetaData(status, fragments, last_entry, version) ==
  [status |-> status,
   fragments |-> fragments,
   last_entry |-> last_entry,
   version |-> version]

EmptyMetaData == MetaData(Nil, <<>>, Nil, 0)

Metadata == MetaData(meta_status, meta_fragments, meta_last_entry, meta_version)

Fragment(first_entry, ensemble) ==
  [first |-> first_entry, ensemble |-> ensemble]

FragmentOK(fragment) ==
  /\ fragment.first \in EntryIds
  /\ fragment.ensemble \in ValidEnsembles

FragmentSequenceOK(fragments) ==
  /\ \A i \in 1..Len(fragments) : FragmentOK(fragments[i])
  /\ \A i \in 1..Len(fragments) :
       \A j \in 1..Len(fragments) :
         i < j => fragments[i].first <= fragments[j].first
  /\ Cardinality({fragments[i].ensemble : i \in 1..Len(fragments)})
       = Len(fragments)

LastFragment(fragments) ==
  IF Len(fragments) = 0 THEN Nil ELSE fragments[Len(fragments)]

FragmentIndexForEntry(entry, fragments) ==
  IF {i \in 1..Len(fragments) : fragments[i].first <= entry} = {}
  THEN Nil
  ELSE LET candidates == {i \in 1..Len(fragments) :
                            fragments[i].first <= entry}
       IN CHOOSE i \in candidates :
            \A j \in candidates :
              \/ fragments[j].first < fragments[i].first
              \/ (fragments[j].first = fragments[i].first /\ j <= i)

FragmentForEntry(entry, fragments) ==
  LET index == FragmentIndexForEntry(entry, fragments)
  IN IF index = Nil THEN Nil ELSE fragments[index]

UsedEnsembles(fragments) ==
  {fragments[i].ensemble : i \in 1..Len(fragments)}

NewEnsembles(fragments, unavailable) ==
  {ensemble \in ValidEnsembles :
     /\ ensemble \notin UsedEnsembles(fragments)
     /\ ensemble \cap unavailable = {}}

ContiguousPrefix(entries) ==
  CHOOSE n \in 0..SendLimit :
    /\ \A entry \in 1..n : entry \in entries
    /\ n = SendLimit \/ n + 1 \notin entries

CurrentEnsemble(client) ==
  IF client.current_fragment = Nil
        \/ client.current_fragment \notin 1..Len(client.metadata.fragments)
  THEN {}
  ELSE client.metadata.fragments[client.current_fragment].ensemble

CurrentFragmentFirst(client) ==
  IF client.current_fragment = Nil
        \/ client.current_fragment \notin 1..Len(client.metadata.fragments)
  THEN 1
  ELSE client.metadata.fragments[client.current_fragment].first

CurrentClient(client) ==
  /\ client.metadata_version = meta_version
  /\ client.metadata = Metadata

ActiveClient(client) ==
  client.status \in {STATUS_OPEN, STATUS_IN_RECOVERY}

AddOp(entry, ensemble, recovery, acknowledgers) ==
  [entry |-> entry,
   ensemble |-> ensemble,
   recovery |-> recovery,
   acknowledgers |-> acknowledgers]

AddOpType ==
  [entry : EntryIds,
   ensemble : ValidEnsembles,
   recovery : BOOLEAN,
   acknowledgers : SUBSET Bookies]

PendingEntries(client) == {op.entry : op \in client.pending}

LowestPendingEntry(client) ==
  CHOOSE entry \in PendingEntries(client) :
    \A other \in PendingEntries(client) : entry <= other

Message(kind, cid, bookie, entry, ensemble, recovery, success, value, lac) ==
  [kind |-> kind,
   cid |-> cid,
   bookie |-> bookie,
   entry |-> entry,
   ensemble |-> ensemble,
   recovery |-> recovery,
   success |-> success,
   value |-> value,
   lac |-> lac]

AddRequest(cid, bookie, entry, ensemble, recovery) ==
  Message(AddEntryRequestMessage, cid, bookie, entry, ensemble, recovery,
          Unknown, Unknown, Unknown)

AddResponse(cid, bookie, entry, ensemble, recovery, success, lac) ==
  Message(AddEntryResponseMessage, cid, bookie, entry, ensemble, recovery,
          success, IF success THEN OK ELSE Unknown, lac)

FenceRequest(cid, bookie, ensemble) ==
  Message(FenceRequestMessage, cid, bookie, 0, ensemble, TRUE,
          Unknown, Unknown, Unknown)

FenceResponse(cid, bookie, ensemble, success, lac) ==
  Message(FenceResponseMessage, cid, bookie, 0, ensemble, TRUE,
          success, Unknown, lac)

ReadRequest(cid, bookie, entry, ensemble) ==
  Message(ReadRequestMessage, cid, bookie, entry, ensemble, TRUE,
          Unknown, Unknown, Unknown)

ReadResponse(cid, bookie, entry, ensemble, success, value, lac) ==
  Message(ReadResponseMessage, cid, bookie, entry, ensemble, TRUE,
          success, value, lac)

MessageType ==
  [kind : MessageKinds,
   cid : Clients,
   bookie : Bookies,
   entry : 0..(SendLimit + 1),
   ensemble : ValidEnsembles,
   recovery : BOOLEAN,
   success : {TRUE, FALSE, Unknown},
   value : EntryIds \cup {NoSuchEntry, Unknown, OK, NeedMoreResponses},
   lac : (0..SendLimit) \cup {Unknown}]

EmptyClient ==
  [status |-> Nil,
   role |-> Nil,
   metadata |-> EmptyMetaData,
   metadata_version |-> 0,
   current_fragment |-> Nil,
   pending |-> {},
   last_pushed |-> 0,
   last_confirmed |-> 0,
   acknowledgers |-> [entry \in EntryIds |-> {}],
   confirmed_fences |-> {},
   fence_lacs |-> [bookie \in Bookies |-> Unknown],
   recovery_phase |-> Nil,
   recovery_entry |-> 1,
   read_responders |-> {},
   positive_responders |-> {},
   negative_responders |-> {},
   recovery_value |-> Unknown,
   durable |-> {},
   app_acked |-> {},
   recovered |-> {},
   change_needed |-> FALSE,
   unavailable |-> {}]

MetaDataOK(metadata) ==
  /\ metadata.status \in {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED}
  /\ FragmentSequenceOK(metadata.fragments)
  /\ metadata.last_entry \in {Nil} \cup (0..SendLimit)
  /\ metadata.version \in Nat

ClientOK(client) ==
  /\ client.status \in StatusValues
  /\ client.role \in {Nil, "writer", "recovery"}
  /\ MetaDataOK(client.metadata)
  /\ client.metadata_version = client.metadata.version
  /\ client.current_fragment \in {Nil} \cup Nat
  /\ client.pending \subseteq AddOpType
  /\ client.last_pushed \in 0..SendLimit
  /\ client.last_confirmed \in 0..SendLimit
  /\ client.last_confirmed <= client.last_pushed
  /\ client.acknowledgers \in [EntryIds -> SUBSET Bookies]
  /\ client.confirmed_fences \subseteq Bookies
  /\ client.fence_lacs \in [Bookies -> ((0..SendLimit) \cup {Unknown})]
  /\ client.recovery_phase \in {Nil, "fencing", "reading", "read_wait",
                                  "write_back", "write_ack_wait", "close",
                                  "done", "aborted"}
  /\ client.recovery_entry \in 1..(SendLimit + 1)
  /\ client.read_responders \subseteq Bookies
  /\ client.positive_responders \subseteq client.read_responders
  /\ client.negative_responders \subseteq client.read_responders
  /\ client.positive_responders \cap client.negative_responders = {}
  /\ client.recovery_value \in EntryIds \cup
                              {NoSuchEntry, Unknown, NeedMoreResponses}
  /\ client.durable \subseteq EntryIds
  /\ client.app_acked \subseteq EntryIds
  /\ client.recovered \subseteq EntryIds
  /\ client.change_needed \in BOOLEAN
  /\ client.unavailable \subseteq Bookies

Mirror ==
  /\ V1 = meta_status
  /\ V2 = meta_fragments
  /\ V3 = meta_last_entry
  /\ V4 = meta_version
  /\ V5 = b_entries
  /\ V6 = b_fenced
  /\ V7 = b_lac
  /\ V8 = clients
  /\ V9 = messages

AckedEntries ==
  UNION {clients[cid].app_acked : cid \in Clients}

EntryIsReadable(entry) ==
  LET fragment == FragmentForEntry(entry, meta_fragments)
  IN IF fragment = Nil
     THEN FALSE
     ELSE (Cardinality({bookie \in fragment.ensemble :
                         entry \in b_entries[bookie]}) >= AckQuorum /\
           \A quorum \in SUBSET fragment.ensemble :
             Cardinality(quorum) = FenceQuorum =>
               \E bookie \in quorum : entry \in b_entries[bookie])

CanAcceptAddResponse(client) ==
  /\ CurrentClient(client)
  /\ ((client.role = "writer" /\ client.status = STATUS_OPEN /\
       meta_status = STATUS_OPEN)
      \/ (client.role = "recovery" /\
          client.status = STATUS_IN_RECOVERY /\
          meta_status = STATUS_IN_RECOVERY /\
          client.recovery_phase = "write_ack_wait"))

CanChangeEnsemble(client) ==
  /\ CurrentClient(client)
  /\ ((client.role = "writer" /\ client.status = STATUS_OPEN /\
       meta_status = STATUS_OPEN)
      \/ (client.role = "recovery" /\
          client.status = STATUS_IN_RECOVERY /\
          meta_status = STATUS_IN_RECOVERY /\
          client.recovery_phase = "write_ack_wait"))

Init ==
  /\ Assumptions
  /\ meta_status = Nil
  /\ meta_fragments = <<>>
  /\ meta_last_entry = Nil
  /\ meta_version = 0
  /\ b_entries = [bookie \in Bookies |-> {}]
  /\ b_fenced = [bookie \in Bookies |-> FALSE]
  /\ b_lac = [bookie \in Bookies |-> 0]
  /\ clients = [cid \in Clients |-> EmptyClient]
  /\ messages = {}
  /\ Mirror

ClientCreatesLedger(cid) ==
  /\ cid \in Clients
  /\ meta_status = Nil
  /\ clients[cid].status = Nil
  /\ \E ensemble \in ValidEnsembles :
       LET new_fragments == <<Fragment(1, ensemble)>>
           new_metadata == MetaData(STATUS_OPEN, new_fragments, Nil,
                                    meta_version + 1)
           client == clients[cid]
           new_client ==
             [client EXCEPT
               !.status = STATUS_OPEN,
               !.role = "writer",
               !.metadata = new_metadata,
               !.metadata_version = new_metadata.version,
               !.current_fragment = 1,
               !.pending = {},
               !.last_pushed = 0,
               !.last_confirmed = 0,
               !.acknowledgers = [entry \in EntryIds |-> {}],
               !.durable = {},
               !.app_acked = {},
               !.recovered = {},
               !.change_needed = FALSE,
               !.unavailable = {}]
       IN /\ meta_status' = STATUS_OPEN
          /\ meta_fragments' = new_fragments
          /\ meta_last_entry' = Nil
          /\ meta_version' = meta_version + 1
          /\ clients' = [clients EXCEPT ![cid] = new_client]
          /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>
          /\ Mirror'

ClientSendsAddEntryRequests(cid) ==
  /\ cid \in Clients
  /\ LET client == clients[cid]
         ensemble == CurrentEnsemble(client)
         entry == client.last_pushed + 1
     IN /\ client.role = "writer"
        /\ client.status = STATUS_OPEN
        /\ CurrentClient(client)
        /\ meta_status = STATUS_OPEN
        /\ client.change_needed = FALSE
        /\ client.last_pushed < SendLimit
        /\ Cardinality(client.pending) < InflightLimit
        /\ ensemble \in ValidEnsembles
        /\ \A pending_op \in client.pending : pending_op.ensemble = ensemble
        /\ LET operation == AddOp(entry, ensemble, FALSE, {})
               new_client ==
                 [client EXCEPT
                   !.pending = client.pending \cup {operation},
                   !.last_pushed = entry,
                   !.acknowledgers[entry] = {}]
           IN /\ clients' = [clients EXCEPT ![cid] = new_client]
              /\ messages' = messages \cup
                    {AddRequest(cid, bookie, entry, ensemble, FALSE) :
                     bookie \in ensemble}
              /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                              meta_version, b_entries, b_fenced, b_lac>>
              /\ Mirror'

BookieProcessesAddEntryRequest(message) ==
  /\ message \in messages
  /\ message.kind = AddEntryRequestMessage
  /\ LET bookie == message.bookie
         success == ~b_fenced[bookie] \/ message.recovery
         new_entries ==
           IF success
           THEN [b_entries EXCEPT ![bookie] = b_entries[bookie] \cup {message.entry}]
           ELSE b_entries
         new_lac ==
           IF success
           THEN [b_lac EXCEPT ![bookie] =
                   ContiguousPrefix(b_entries[bookie] \cup {message.entry})]
           ELSE b_lac
         response == AddResponse(message.cid, bookie, message.entry,
                                 message.ensemble, message.recovery, success,
                                 IF success THEN new_lac[bookie] ELSE b_lac[bookie])
     IN /\ b_entries' = new_entries
        /\ b_fenced' = b_fenced
        /\ b_lac' = new_lac
        /\ messages' = (messages \ {message}) \cup {response}
        /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                        meta_version, clients>>
        /\ Mirror'

BookieProcessesFenceRequest(message) ==
  /\ message \in messages
  /\ message.kind = FenceRequestMessage
  /\ LET bookie == message.bookie
         response == FenceResponse(message.cid, bookie, message.ensemble,
                                   TRUE, b_lac[bookie])
     IN /\ b_fenced' = [b_fenced EXCEPT ![bookie] = TRUE]
        /\ messages' = (messages \ {message}) \cup {response}
        /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                        meta_version, b_entries, b_lac, clients>>
        /\ Mirror'

BookieProcessesReadRequest(message) ==
  /\ message \in messages
  /\ message.kind = ReadRequestMessage
  /\ LET bookie == message.bookie
         value == IF message.entry \in b_entries[bookie]
                  THEN message.entry ELSE NoSuchEntry
         response == ReadResponse(message.cid, bookie, message.entry,
                                  message.ensemble, TRUE, value, b_lac[bookie])
     IN /\ b_fenced' = [b_fenced EXCEPT ![bookie] = TRUE]
        /\ messages' = (messages \ {message}) \cup {response}
        /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                        meta_version, b_entries, b_lac, clients>>
        /\ Mirror'

FailedResponse(message) ==
  IF message.kind = AddEntryRequestMessage
  THEN AddResponse(message.cid, message.bookie, message.entry,
                   message.ensemble, message.recovery, FALSE,
                   b_lac[message.bookie])
  ELSE IF message.kind = FenceRequestMessage
       THEN FenceResponse(message.cid, message.bookie, message.ensemble,
                          FALSE, b_lac[message.bookie])
       ELSE ReadResponse(message.cid, message.bookie, message.entry,
                         message.ensemble, FALSE, Unknown,
                         b_lac[message.bookie])

BookieRejectsRequest(message) ==
  /\ message \in messages
  /\ message.kind \in RequestKinds
  /\ messages' = (messages \ {message}) \cup {FailedResponse(message)}
  /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry, meta_version,
                  b_entries, b_fenced, b_lac, clients>>
  /\ Mirror'

ClientReceivesAddConfirmedResponse(cid) ==
  /\ cid \in Clients
  /\ \E message \in messages :
       /\ message.kind = AddEntryResponseMessage
       /\ message.cid = cid
       /\ message.success = TRUE
       /\ LET client == clients[cid]
          IN /\ CanAcceptAddResponse(client)
             /\ \E operation \in client.pending :
                  /\ operation.entry = message.entry
                  /\ operation.ensemble = message.ensemble
                  /\ operation.recovery = message.recovery
                  /\ operation.ensemble = CurrentEnsemble(client)
                  /\ message.bookie \in operation.ensemble
                  /\ LET acknowledgers == operation.acknowledgers \cup {message.bookie}
                         confirmed == Cardinality(acknowledgers) >= AckQuorum
                         durable == IF confirmed
                                    THEN client.durable \cup {operation.entry}
                                    ELSE client.durable
                         app_acked == IF confirmed /\ ~operation.recovery
                                      THEN client.app_acked \cup {operation.entry}
                                      ELSE client.app_acked
                         recovered == IF confirmed /\ operation.recovery
                                      THEN client.recovered \cup {operation.entry}
                                      ELSE client.recovered
                         pending == IF confirmed
                                    THEN client.pending \ {operation}
                                    ELSE (client.pending \ {operation}) \cup
                                         {[operation EXCEPT !.acknowledgers = acknowledgers]}
                         phase == IF confirmed /\ operation.recovery
                                  THEN "reading" ELSE client.recovery_phase
                         recovery_entry == IF confirmed /\ operation.recovery
                                           THEN operation.entry + 1
                                           ELSE client.recovery_entry
                         recovery_value == IF confirmed /\ operation.recovery
                                           THEN Unknown ELSE client.recovery_value
                         last_confirmed == IF confirmed
                                           THEN ContiguousPrefix(durable)
                                           ELSE client.last_confirmed
                         new_client ==
                           [client EXCEPT
                             !.pending = pending,
                             !.acknowledgers[operation.entry] = acknowledgers,
                             !.last_confirmed = last_confirmed,
                             !.recovery_phase = phase,
                             !.recovery_entry = recovery_entry,
                             !.recovery_value = recovery_value,
                             !.durable = durable,
                             !.app_acked = app_acked,
                             !.recovered = recovered]
                     IN /\ clients' = [clients EXCEPT ![cid] = new_client]
                        /\ messages' = messages \ {message}
                        /\ UNCHANGED <<meta_status, meta_fragments,
                                        meta_last_entry, meta_version,
                                        b_entries, b_fenced, b_lac>>
                        /\ Mirror'

ClientReceivesAddFencedResponse(cid) ==
  /\ cid \in Clients
  /\ \E message \in messages :
       /\ message.kind = AddEntryResponseMessage
       /\ message.cid = cid
       /\ message.success = FALSE
       /\ LET client == clients[cid]
          IN /\ CanAcceptAddResponse(client)
             /\ \E operation \in client.pending :
                  /\ operation.entry = message.entry
                  /\ operation.ensemble = message.ensemble
                  /\ operation.recovery = message.recovery
                  /\ operation.ensemble = CurrentEnsemble(client)
                  /\ LET new_client ==
                           [client EXCEPT
                             !.change_needed = TRUE,
                             !.unavailable = client.unavailable \cup {message.bookie}]
                     IN /\ clients' = [clients EXCEPT ![cid] = new_client]
                        /\ messages' = messages \ {message}
                        /\ UNCHANGED <<meta_status, meta_fragments,
                                        meta_last_entry, meta_version,
                                        b_entries, b_fenced, b_lac>>
                        /\ Mirror'

ClientChangesEnsemble(cid) ==
  /\ cid \in Clients
  /\ LET client == clients[cid]
         old_ensemble == CurrentEnsemble(client)
     IN /\ CanChangeEnsemble(client)
        /\ client.change_needed
        /\ client.pending # {}
        /\ \A operation \in client.pending : operation.ensemble = old_ensemble
        /\ \E ensemble \in NewEnsembles(meta_fragments, client.unavailable) :
             LET first_entry == LowestPendingEntry(client)
                 new_fragments == Append(meta_fragments,
                                         Fragment(first_entry, ensemble))
                 new_metadata == MetaData(meta_status, new_fragments,
                                          meta_last_entry, meta_version + 1)
                 new_client ==
                   [client EXCEPT
                     !.metadata = new_metadata,
                     !.metadata_version = new_metadata.version,
                     !.current_fragment = Len(new_fragments),
                     !.change_needed = FALSE]
             IN /\ meta_status' = meta_status
                /\ meta_fragments' = new_fragments
                /\ meta_last_entry' = meta_last_entry
                /\ meta_version' = meta_version + 1
                /\ clients' = [clients EXCEPT ![cid] = new_client]
                /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>
                /\ Mirror'

ClientResendsPendingAddOp(cid) ==
  /\ cid \in Clients
  /\ LET client == clients[cid]
         ensemble == CurrentEnsemble(client)
     IN /\ CanChangeEnsemble(client)
        /\ ~client.change_needed
        /\ ensemble \in ValidEnsembles
        /\ \E operation \in client.pending :
             /\ operation.ensemble # ensemble
             /\ LET new_operation ==
                      AddOp(operation.entry, ensemble, operation.recovery, {})
                    new_client ==
                      [client EXCEPT
                        !.pending = (client.pending \ {operation}) \cup
                                    {new_operation},
                        !.acknowledgers[operation.entry] = {}]
                IN /\ clients' = [clients EXCEPT ![cid] = new_client]
                   /\ messages' = messages \cup
                         {AddRequest(cid, bookie, operation.entry, ensemble,
                                     operation.recovery) : bookie \in ensemble}
                   /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                                   meta_version, b_entries, b_fenced, b_lac>>
                   /\ Mirror'

ClientClosesLedgerSuccess(cid) ==
  /\ cid \in Clients
  /\ LET client == clients[cid]
     IN /\ client.role = "writer"
        /\ client.status = STATUS_OPEN
        /\ CurrentClient(client)
        /\ meta_status = STATUS_OPEN
        /\ client.pending = {}
        /\ ~client.change_needed
        /\ LET new_metadata == MetaData(STATUS_CLOSED, meta_fragments,
                                         client.last_confirmed,
                                         meta_version + 1)
               new_client ==
                 [client EXCEPT
                   !.status = STATUS_CLOSED,
                   !.metadata = new_metadata,
                   !.metadata_version = new_metadata.version]
           IN /\ meta_status' = STATUS_CLOSED
              /\ meta_fragments' = meta_fragments
              /\ meta_last_entry' = client.last_confirmed
              /\ meta_version' = meta_version + 1
              /\ clients' = [clients EXCEPT ![cid] = new_client]
              /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>
              /\ Mirror'

ClientClosesLedgerFail(cid) ==
  /\ cid \in Clients
  /\ LET client == clients[cid]
     IN /\ client.role = "writer"
        /\ client.status = STATUS_OPEN
        /\ (~CurrentClient(client)
            \/ meta_status # STATUS_OPEN
            \/ (client.change_needed /\
                NewEnsembles(meta_fragments, client.unavailable) = {}))
        /\ LET new_client ==
                 [client EXCEPT
                   !.status = CLIENT_WITHDRAWN,
                   !.change_needed = FALSE]
           IN /\ clients' = [clients EXCEPT ![cid] = new_client]
              /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                              meta_version, b_entries, b_fenced, b_lac,
                              messages>>
              /\ Mirror'

ClientStartsRecovery(cid) ==
  /\ cid \in Clients
  /\ meta_status = STATUS_OPEN
  /\ Len(meta_fragments) > 0
  /\ LET client == clients[cid]
         last_fragment == LastFragment(meta_fragments)
         first_entry == last_fragment.first
     IN /\ (client.status = Nil
            \/ (client.status = STATUS_OPEN /\ client.role = "writer"))
        /\ LET new_metadata == MetaData(STATUS_IN_RECOVERY, meta_fragments,
                                         meta_last_entry, meta_version + 1)
               new_client ==
                 [client EXCEPT
                   !.status = STATUS_IN_RECOVERY,
                   !.role = "recovery",
                   !.metadata = new_metadata,
                   !.metadata_version = new_metadata.version,
                   !.current_fragment = Len(meta_fragments),
                   !.pending = {},
                   !.last_pushed = first_entry - 1,
                   !.last_confirmed = first_entry - 1,
                   !.acknowledgers = [entry \in EntryIds |-> {}],
                   !.confirmed_fences = {},
                   !.fence_lacs = [bookie \in Bookies |-> Unknown],
                   !.recovery_phase = "fencing",
                   !.recovery_entry = first_entry,
                   !.read_responders = {},
                   !.positive_responders = {},
                   !.negative_responders = {},
                   !.recovery_value = Unknown,
                   !.durable = 1..(first_entry - 1),
                   !.recovered = {},
                   !.change_needed = FALSE,
                   !.unavailable = {}]
           IN /\ meta_status' = STATUS_IN_RECOVERY
              /\ meta_fragments' = meta_fragments
              /\ meta_last_entry' = meta_last_entry
              /\ meta_version' = meta_version + 1
              /\ clients' = [clients EXCEPT ![cid] = new_client]
              /\ messages' = messages \cup
                    {FenceRequest(cid, bookie, last_fragment.ensemble) :
                     bookie \in last_fragment.ensemble}
              /\ UNCHANGED <<b_entries, b_fenced, b_lac>>
              /\ Mirror'

ClientReceivesFencingReadLacResponse(cid) ==
  /\ cid \in Clients
  /\ \E message \in messages :
       /\ message.kind = FenceResponseMessage
       /\ message.cid = cid
       /\ message.success = TRUE
       /\ LET client == clients[cid]
          IN /\ client.role = "recovery"
             /\ client.status = STATUS_IN_RECOVERY
             /\ CurrentClient(client)
             /\ meta_status = STATUS_IN_RECOVERY
             /\ client.recovery_phase = "fencing"
             /\ message.ensemble = CurrentEnsemble(client)
             /\ message.bookie \notin client.confirmed_fences
             /\ LET fences == client.confirmed_fences \cup {message.bookie}
                    phase == IF Cardinality(fences) >= FenceQuorum
                             THEN "reading" ELSE "fencing"
                    new_client ==
                      [client EXCEPT
                        !.confirmed_fences = fences,
                        !.fence_lacs[message.bookie] = message.lac,
                        !.recovery_phase = phase]
                IN /\ clients' = [clients EXCEPT ![cid] = new_client]
                   /\ messages' = messages \ {message}
                   /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                                   meta_version, b_entries, b_fenced, b_lac>>
                   /\ Mirror'

ClientSendsRecoveryReadRequests(cid) ==
  /\ cid \in Clients
  /\ LET client == clients[cid]
         ensemble == CurrentEnsemble(client)
         entry == client.recovery_entry
     IN /\ client.role = "recovery"
        /\ client.status = STATUS_IN_RECOVERY
        /\ CurrentClient(client)
        /\ meta_status = STATUS_IN_RECOVERY
        /\ client.recovery_phase = "reading"
        /\ ensemble \in ValidEnsembles
        /\ LET new_client ==
                 [client EXCEPT
                   !.recovery_phase = "read_wait",
                   !.read_responders = {},
                   !.positive_responders = {},
                   !.negative_responders = {},
                   !.recovery_value = Unknown]
           IN /\ clients' = [clients EXCEPT ![cid] = new_client]
              /\ messages' = messages \cup
                    {ReadRequest(cid, bookie, entry, ensemble) :
                     bookie \in ensemble}
              /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                              meta_version, b_entries, b_fenced, b_lac>>
              /\ Mirror'

ClientReceivesRecoveryReadResponse(cid) ==
  /\ cid \in Clients
  /\ \E message \in messages :
       /\ message.kind = ReadResponseMessage
       /\ message.cid = cid
       /\ message.success = TRUE
       /\ LET client == clients[cid]
          IN /\ client.role = "recovery"
             /\ client.status = STATUS_IN_RECOVERY
             /\ CurrentClient(client)
             /\ meta_status = STATUS_IN_RECOVERY
             /\ client.recovery_phase = "read_wait"
             /\ message.ensemble = CurrentEnsemble(client)
             /\ message.entry = client.recovery_entry
             /\ message.bookie \notin client.read_responders
             /\ message.value \in {message.entry, NoSuchEntry}
             /\ LET responders == client.read_responders \cup {message.bookie}
                    negative == message.value = NoSuchEntry
                    negatives == IF negative
                                 THEN client.negative_responders \cup {message.bookie}
                                 ELSE client.negative_responders
                    positives == IF negative
                                 THEN client.positive_responders
                                 ELSE client.positive_responders \cup {message.bookie}
                    phase == IF negative
                             THEN IF Cardinality(negatives) >= FenceQuorum
                                  THEN "close" ELSE "read_wait"
                             ELSE "write_back"
                    value == IF negative
                             THEN IF Cardinality(negatives) >= FenceQuorum
                                  THEN NoSuchEntry ELSE NeedMoreResponses
                             ELSE message.value
                    new_client ==
                      [client EXCEPT
                        !.read_responders = responders,
                        !.negative_responders = negatives,
                        !.positive_responders = positives,
                        !.recovery_phase = phase,
                        !.recovery_value = value]
                IN /\ clients' = [clients EXCEPT ![cid] = new_client]
                   /\ messages' = messages \ {message}
                   /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                                   meta_version, b_entries, b_fenced, b_lac>>
                   /\ Mirror'

ClientWritesBackEntry(cid) ==
  /\ cid \in Clients
  /\ LET client == clients[cid]
         ensemble == CurrentEnsemble(client)
         entry == client.recovery_entry
     IN /\ client.role = "recovery"
        /\ client.status = STATUS_IN_RECOVERY
        /\ CurrentClient(client)
        /\ meta_status = STATUS_IN_RECOVERY
        /\ client.recovery_phase = "write_back"
        /\ client.recovery_value = entry
        /\ client.pending = {}
        /\ ~client.change_needed
        /\ entry \in EntryIds
        /\ ensemble \in ValidEnsembles
        /\ LET operation == AddOp(entry, ensemble, TRUE, {})
               new_client ==
                 [client EXCEPT
                   !.pending = {operation},
                   !.last_pushed = entry,
                   !.acknowledgers[entry] = {},
                   !.recovery_phase = "write_ack_wait"]
           IN /\ clients' = [clients EXCEPT ![cid] = new_client]
              /\ messages' = messages \cup
                    {AddRequest(cid, bookie, entry, ensemble, TRUE) :
                     bookie \in ensemble}
              /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                              meta_version, b_entries, b_fenced, b_lac>>
              /\ Mirror'

RecoveryClientClosesLedger(cid) ==
  /\ cid \in Clients
  /\ LET client == clients[cid]
         final_entry == client.recovery_entry - 1
     IN /\ client.role = "recovery"
        /\ client.status = STATUS_IN_RECOVERY
        /\ CurrentClient(client)
        /\ meta_status = STATUS_IN_RECOVERY
        /\ client.recovery_phase = "close"
        /\ LET new_metadata == MetaData(STATUS_CLOSED, meta_fragments,
                                         final_entry, meta_version + 1)
               new_client ==
                 [client EXCEPT
                   !.status = STATUS_CLOSED,
                   !.metadata = new_metadata,
                   !.metadata_version = new_metadata.version,
                   !.last_confirmed = final_entry,
                   !.recovery_phase = "done"]
           IN /\ meta_status' = STATUS_CLOSED
              /\ meta_fragments' = meta_fragments
              /\ meta_last_entry' = final_entry
              /\ meta_version' = meta_version + 1
              /\ clients' = [clients EXCEPT ![cid] = new_client]
              /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>
              /\ Mirror'

RecoveryClientAborts(cid) ==
  /\ cid \in Clients
  /\ \E message \in messages :
       /\ message.cid = cid
       /\ message.kind \in {FenceResponseMessage, ReadResponseMessage}
       /\ message.success = FALSE
       /\ LET client == clients[cid]
          IN /\ client.role = "recovery"
             /\ client.status = STATUS_IN_RECOVERY
             /\ LET new_client ==
                      [client EXCEPT
                        !.status = RECOVERY_ABORTED,
                        !.pending = {},
                        !.recovery_phase = "aborted",
                        !.change_needed = FALSE]
                IN /\ clients' = [clients EXCEPT ![cid] = new_client]
                   /\ messages' = messages \ {message}
                   /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                                   meta_version, b_entries, b_fenced, b_lac>>
                   /\ Mirror'

Next ==
  \/ \E cid \in Clients : ClientCreatesLedger(cid)
  \/ \E cid \in Clients : ClientSendsAddEntryRequests(cid)
  \/ \E message \in messages : BookieProcessesAddEntryRequest(message)
  \/ \E message \in messages : BookieProcessesFenceRequest(message)
  \/ \E message \in messages : BookieProcessesReadRequest(message)
  \/ \E message \in messages : BookieRejectsRequest(message)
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
  \/ \E cid \in Clients : RecoveryClientAborts(cid)

TypeOK ==
  /\ Assumptions
  /\ meta_status \in {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED}
  /\ FragmentSequenceOK(meta_fragments)
  /\ meta_last_entry \in {Nil} \cup (0..SendLimit)
  /\ meta_version \in Nat
  /\ b_entries \in [Bookies -> SUBSET EntryIds]
  /\ b_fenced \in [Bookies -> BOOLEAN]
  /\ b_lac \in [Bookies -> (0..SendLimit)]
  /\ \A bookie \in Bookies : b_lac[bookie] = ContiguousPrefix(b_entries[bookie])
  /\ \A cid \in Clients : ClientOK(clients[cid])
  /\ messages \subseteq MessageType
  /\ Mirror

NoDivergenceBetweenClientAndMetaData ==
  \A cid \in Clients :
    clients[cid].metadata_version = meta_version =>
      clients[cid].metadata = Metadata

AllAckedEntriesAreReadable ==
  /\ \A entry \in AckedEntries : EntryIsReadable(entry)
  /\ meta_status = STATUS_CLOSED =>
       \A entry \in AckedEntries : entry <= meta_last_entry

Liveness ==
  <>([](\A cid \in Clients :
        clients[cid].status \notin {STATUS_OPEN, STATUS_IN_RECOVERY}))

O1(c, entry_id, bookie) ==
  /\ entry_id \in c.app_acked
  /\ bookie \in CurrentEnsemble(c)
  /\ entry_id \in b_entries[bookie]

O2 == Metadata
O3 == ValidEnsembles
O4 == AckedEntries
O5 == TypeOK
O6 == NoDivergenceBetweenClientAndMetaData
O7(ensemble, entry_id) ==
  Cardinality({bookie \in ensemble : entry_id \in b_entries[bookie]}) >= AckQuorum
O8 == AllAckedEntriesAreReadable
O9 == Liveness
O10 == messages
O11(fragment_id, fragments) ==
  IF fragment_id \in 1..Len(fragments) THEN fragments[fragment_id] ELSE Nil
O12(entry_id, fragments) == FragmentForEntry(entry_id, fragments)
O13(c, entry, ensemble, recovery) == AddOp(entry, ensemble, recovery, {})
O14(add_entry_msg, success) ==
  AddResponse(add_entry_msg.cid, add_entry_msg.bookie, add_entry_msg.entry,
              add_entry_msg.ensemble, add_entry_msg.recovery, success,
              b_lac[add_entry_msg.bookie])
O15(c, ensemble) == CurrentEnsemble(c) = ensemble
O16(msg) == msg.kind \in RequestKinds
O17(msg) == msg.kind \in ResponseKinds
O18(c, entry_id, ensemble) ==
  \E operation \in c.pending :
    /\ operation.entry = entry_id
    /\ operation.ensemble = ensemble
O19(s, cohort_size) == Cardinality(s) = cohort_size
O20(cid) == clients[cid]
O21(confirmed) == ContiguousPrefix(confirmed)
O22(c, confirmed, lac) ==
  IF ContiguousPrefix(confirmed) > lac THEN ContiguousPrefix(confirmed) ELSE lac
O23(op, curr_fragment) == op.ensemble = curr_fragment.ensemble
O24 == FenceQuorum
O25 == UsedEnsembles(meta_fragments)
O26 == NewEnsembles(meta_fragments, {})
O27(c) == CurrentClient(c)
O28(c, msg, responses) ==
  /\ msg.bookie \notin responses
  /\ msg.cid \in Clients
  /\ c = clients[msg.cid]
O29(c, op) == c.pending \ {op}
O30 == RequestKinds
O31 == ResponseKinds
O32 == MessageType
O33(c, responses) == Cardinality(responses) >= FenceQuorum
O34 == FragmentSequenceOK(meta_fragments)
O35(include_bookies, exclude_bookies) ==
  {ensemble \in ValidEnsembles :
     /\ include_bookies \subseteq ensemble
     /\ ensemble \cap exclude_bookies = {}}
O36(c, pending_op) == pending_op \in c.pending
O37 == \A bookie \in Bookies : b_lac[bookie] = ContiguousPrefix(b_entries[bookie])
O38 == TypeOK /\ NoDivergenceBetweenClientAndMetaData /\
       AllAckedEntriesAreReadable
O39(c, first_entry_id, new_ensemble) ==
  Append(c.metadata.fragments, Fragment(first_entry_id, new_ensemble))
O40 == \A cid \in Clients :
         ~ActiveClient(clients[cid]) \/ CurrentClient(clients[cid])
O41 == \A cid \in Clients :
         clients[cid].change_needed => clients[cid].pending # {}

A1 == \E message \in messages : BookieProcessesAddEntryRequest(message)
A2 == \E message \in messages : BookieProcessesFenceRequest(message)
A3 == \E message \in messages : BookieProcessesReadRequest(message)
A4 == \E message \in messages : BookieRejectsRequest(message)
A5(c, recovery) ==
  \E cid \in Clients :
    /\ clients[cid] = c
    /\ IF recovery THEN ClientWritesBackEntry(cid)
       ELSE ClientSendsAddEntryRequests(cid)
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
  \E cid \in Clients :
    /\ include_bookies \subseteq Bookies
    /\ exclude_bookies \subseteq Bookies
    /\ ClientChangesEnsemble(cid)
A20 == \E cid \in Clients : RecoveryClientAborts(cid)
A21 == \E cid \in Clients : ClientClosesLedgerFail(cid)
A22(c, msg, responses) ==
  /\ msg \in messages
  /\ responses \subseteq Bookies
  /\ \E cid \in Clients :
       /\ clients[cid] = c
       /\ ClientReceivesAddConfirmedResponse(cid)
A23(c, msg, responses) ==
  /\ msg \in messages
  /\ responses \subseteq Bookies
  /\ \E cid \in Clients :
       /\ clients[cid] = c
       /\ ClientReceivesAddFencedResponse(cid)
A24(c, msg, responses) ==
  /\ msg \in messages
  /\ responses \subseteq Bookies
  /\ \E cid \in Clients :
       /\ clients[cid] = c
       /\ ClientReceivesRecoveryReadResponse(cid)
A25(c, is_recovery) ==
  \E cid \in Clients :
    /\ clients[cid] = c
    /\ IF is_recovery THEN ClientWritesBackEntry(cid)
       ELSE ClientSendsAddEntryRequests(cid)
A26(cid) == RecoveryClientClosesLedger(cid)
A27(cid) == RecoveryClientAborts(cid)
A28(cid) == \E message \in messages : BookieProcessesAddEntryRequest(message)
A29(cid) == \E message \in messages : BookieRejectsRequest(message)
A30(c, is_recovery) ==
  \E cid \in Clients :
    /\ clients[cid] = c
    /\ IF is_recovery THEN RecoveryClientAborts(cid)
       ELSE ClientClosesLedgerFail(cid)
A31(c, entry) ==
  \E cid \in Clients :
    /\ clients[cid] = c
    /\ c.recovery_entry = entry
    /\ ClientWritesBackEntry(cid)
A32(ensemble, include_bookies, exclude_bookies) ==
  /\ ensemble \in O35(include_bookies, exclude_bookies)
  /\ \E cid \in Clients : ClientChangesEnsemble(cid)

Spec == Init /\ [][Next]_vars

=============================================================================
