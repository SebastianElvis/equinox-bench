------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets, Sequences, TLC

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

NaturalVars ==
    <<meta_status, meta_fragments, meta_last_entry, meta_version,
      b_entries, b_fenced, b_lac, clients, messages>>

vars ==
    <<meta_status, meta_fragments, meta_last_entry, meta_version,
      b_entries, b_fenced, b_lac, clients, messages,
      V1, V2, V3, V4, V5, V6, V7, V8, V9>>

EntryIds == 1..SendLimit
RecoveryEntryIds == 1..(SendLimit + 1)
ReadQuorum == WriteQuorum - AckQuorum + 1
Ensembles == {ensemble \in SUBSET Bookies :
                Cardinality(ensemble) = WriteQuorum}
MessageKinds ==
    {AddEntryRequestMessage, AddEntryResponseMessage,
     FenceRequestMessage, FenceResponseMessage,
     ReadRequestMessage, ReadResponseMessage}
ClientStatuses ==
    {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED,
     CLIENT_WITHDRAWN, RECOVERY_ABORTED}
MetadataStatuses ==
    {Nil, STATUS_OPEN, STATUS_IN_RECOVERY, STATUS_CLOSED}
RecoveryPhases ==
    {"none", "fencing", "reading", "read_wait", "writing",
     "write_wait", "closing"}

ParametersOK ==
    /\ Bookies # {}
    /\ Clients # {}
    /\ WriteQuorum \in 1..Cardinality(Bookies)
    /\ AckQuorum \in 1..WriteQuorum
    /\ SendLimit \in Nat
    /\ InflightLimit \in Nat \ {0}

MinOf(s) == CHOOSE x \in s : \A y \in s : x <= y
MaxOf(s) == CHOOSE x \in s : \A y \in s : y <= x
MaxNat(x, y) == IF x >= y THEN x ELSE y

Cohorts(s, cohort_size) ==
    {cohort \in SUBSET s : Cardinality(cohort) = cohort_size}

Fragment(first_entry, ensemble) ==
    [first |-> first_entry, ensemble |-> ensemble]

FragmentIndex(entry_id, fragments) ==
    IF Len(fragments) = 0
    THEN 0
    ELSE CHOOSE i \in 1..Len(fragments) :
           /\ fragments[i].first <= entry_id
           /\ \A j \in (i + 1)..Len(fragments) :
                fragments[j].first > entry_id

EnsembleForEntry(entry_id, fragments) ==
    IF Len(fragments) = 0
    THEN {}
    ELSE fragments[FragmentIndex(entry_id, fragments)].ensemble

FragmentStartForEntry(entry_id, fragments) ==
    IF Len(fragments) = 0
    THEN 0
    ELSE fragments[FragmentIndex(entry_id, fragments)].first

PutLastFragment(fragments, first_entry, ensemble) ==
    LET keep == Cardinality({i \in 1..Len(fragments) :
                              fragments[i].first < first_entry})
    IN  [i \in 1..(keep + 1) |->
           IF i <= keep
           THEN fragments[i]
           ELSE Fragment(first_entry, ensemble)]

ReplacementEnsembles(old_ensemble) ==
    IF Ensembles \ {old_ensemble} = {}
    THEN {old_ensemble}
    ELSE Ensembles \ {old_ensemble}

ContiguousPrefix(confirmed) ==
    CHOOSE n \in 0..SendLimit :
      /\ 1..n \subseteq confirmed
      /\ \A m \in (n + 1)..SendLimit : ~(1..m \subseteq confirmed)

EmptyTargets == [entry \in EntryIds |-> {}]
EmptyEntryNumbers == [entry \in EntryIds |-> 0]
EmptyAckers == [entry \in EntryIds |-> {}]
EmptyLacs == [bookie \in Bookies |-> 0]

EmptyClient ==
    [status             |-> Nil,
     view_status        |-> Nil,
     view_fragments     |-> <<>>,
     view_last_entry    |-> Unknown,
     version            |-> 0,
     current_fragment   |-> 0,
     pending            |-> {},
     targets            |-> EmptyTargets,
     op_fragments       |-> EmptyEntryNumbers,
     recovery_ops       |-> {},
     resend             |-> {},
     last_add_pushed    |-> 0,
     last_add_confirmed |-> 0,
     ackers             |-> EmptyAckers,
     confirmed          |-> {},
     acked              |-> {},
     fence_responders   |-> {},
     fence_lacs         |-> EmptyLacs,
     recovery_phase     |-> "none",
     recovery_entry     |-> 1,
     read_responders    |-> {},
     read_positive      |-> {},
     read_negative      |-> {},
     read_result        |-> Unknown,
     write_value        |-> Unknown,
     needs_change       |-> FALSE,
     changed            |-> {}]

Message(kind, cid, bookie, entry_id, fragment_id, version,
        recovery, result, lac, value) ==
    [kind       |-> kind,
     client     |-> cid,
     bookie     |-> bookie,
     entry      |-> entry_id,
     fragment   |-> fragment_id,
     version    |-> version,
     recovery   |-> recovery,
     result     |-> result,
     lac        |-> lac,
     value      |-> value]

AddRequest(cid, bookie, entry_id, fragment_id, version, recovery, lac) ==
    Message(AddEntryRequestMessage, cid, bookie, entry_id, fragment_id,
            version, recovery, Unknown, lac, entry_id)

AddResponse(request, success) ==
    Message(AddEntryResponseMessage, request.client, request.bookie,
            request.entry, request.fragment, request.version,
            request.recovery, IF success THEN OK ELSE NoSuchEntry,
            request.lac, request.entry)

FenceRequest(cid, bookie, fragment_id, version) ==
    Message(FenceRequestMessage, cid, bookie, 0, fragment_id, version,
            TRUE, Unknown, 0, Unknown)

FenceResponse(request, lac) ==
    Message(FenceResponseMessage, request.client, request.bookie, 0,
            request.fragment, request.version, TRUE, OK, lac, Unknown)

ReadRequest(cid, bookie, entry_id, fragment_id, version) ==
    Message(ReadRequestMessage, cid, bookie, entry_id, fragment_id,
            version, TRUE, Unknown, 0, Unknown)

ReadResponse(request, value) ==
    Message(ReadResponseMessage, request.client, request.bookie,
            request.entry, request.fragment, request.version, TRUE,
            IF value = NoSuchEntry THEN NoSuchEntry ELSE OK,
            0, value)

AddRequests(cid, entry_id, ensemble, fragment_id, version, recovery, lac) ==
    {AddRequest(cid, bookie, entry_id, fragment_id, version, recovery, lac) :
       bookie \in ensemble}

FenceRequests(cid, ensemble, fragment_id, version) ==
    {FenceRequest(cid, bookie, fragment_id, version) : bookie \in ensemble}

ReadRequests(cid, entry_id, ensemble, fragment_id, version) ==
    {ReadRequest(cid, bookie, entry_id, fragment_id, version) :
       bookie \in ensemble}

WithoutAddMessages(network, cid, entries, version) ==
    {msg \in network :
      ~(/\ msg.client = cid
        /\ msg.entry \in entries
        /\ msg.version = version
        /\ msg.kind \in
             {AddEntryRequestMessage, AddEntryResponseMessage})}

WithoutFenceMessages(network, cid, version) ==
    {msg \in network :
      ~(/\ msg.client = cid
        /\ msg.version = version
        /\ msg.kind \in {FenceRequestMessage, FenceResponseMessage})}

WithoutReadMessages(network, cid, entry_id, version) ==
    {msg \in network :
      ~(/\ msg.client = cid
        /\ msg.entry = entry_id
        /\ msg.version = version
        /\ msg.kind \in {ReadRequestMessage, ReadResponseMessage})}

IsFragmentSequence(fragments) ==
    /\ Len(fragments) > 0
    /\ \A i \in 1..Len(fragments) :
         /\ fragments[i].first \in EntryIds
         /\ fragments[i].ensemble \in Ensembles
    /\ fragments[1].first = 1
    /\ \A i \in 2..Len(fragments) :
         fragments[i - 1].first < fragments[i].first

IsClient(c) ==
    /\ c.status \in ClientStatuses
    /\ c.view_status \in MetadataStatuses
    /\ c.view_last_entry \in {Unknown} \cup (0..SendLimit)
    /\ c.version \in Nat
    /\ c.current_fragment \in 0..(SendLimit + 1)
    /\ c.pending \subseteq EntryIds
    /\ Cardinality(c.pending) <= InflightLimit
    /\ c.pending \subseteq 1..c.last_add_pushed
    /\ c.recovery_ops \subseteq c.pending
    /\ c.resend \subseteq c.pending
    /\ c.confirmed \subseteq EntryIds
    /\ c.confirmed \subseteq 1..c.last_add_pushed
    /\ c.acked \subseteq c.confirmed
    /\ c.last_add_pushed \in 0..SendLimit
    /\ c.last_add_confirmed \in 0..c.last_add_pushed
    /\ c.acked = 1..c.last_add_confirmed
    /\ DOMAIN c.targets = EntryIds
    /\ \A entry \in EntryIds : c.targets[entry] \subseteq Bookies
    /\ \A entry \in c.pending : c.targets[entry] \in Ensembles
    /\ DOMAIN c.op_fragments = EntryIds
    /\ \A entry \in EntryIds :
         c.op_fragments[entry] \in 0..SendLimit
    /\ DOMAIN c.ackers = EntryIds
    /\ \A entry \in EntryIds : c.ackers[entry] \subseteq Bookies
    /\ c.fence_responders \subseteq Bookies
    /\ DOMAIN c.fence_lacs = Bookies
    /\ \A bookie \in Bookies : c.fence_lacs[bookie] \in 0..SendLimit
    /\ c.recovery_phase \in RecoveryPhases
    /\ c.recovery_entry \in RecoveryEntryIds
    /\ c.read_responders \subseteq Bookies
    /\ c.read_positive \subseteq c.read_responders
    /\ c.read_negative \subseteq c.read_responders
    /\ c.read_positive \cap c.read_negative = {}
    /\ c.read_result \in {Unknown, OK, NoSuchEntry, NeedMoreResponses}
    /\ c.write_value \in {Unknown, NoSuchEntry} \cup EntryIds
    /\ c.needs_change \in BOOLEAN
    /\ c.changed \subseteq EntryIds
    /\ IF c.view_status = Nil
       THEN c.view_fragments = <<>>
       ELSE IsFragmentSequence(c.view_fragments)

IsMessage(msg) ==
    /\ msg.kind \in MessageKinds
    /\ msg.client \in Clients
    /\ msg.bookie \in Bookies
    /\ msg.entry \in 0..(SendLimit + 1)
    /\ msg.fragment \in 0..SendLimit
    /\ msg.version \in Nat
    /\ msg.recovery \in BOOLEAN
    /\ msg.result \in {Unknown, OK, NoSuchEntry}
    /\ msg.lac \in 0..SendLimit
    /\ msg.value \in {Unknown, NoSuchEntry} \cup EntryIds

O38 ==
    /\ ParametersOK
    /\ meta_status \in MetadataStatuses
    /\ meta_last_entry \in {Unknown} \cup (0..SendLimit)
    /\ meta_version \in Nat
    /\ IF meta_status = Nil
       THEN /\ meta_fragments = <<>>
            /\ meta_last_entry = Unknown
            /\ meta_version = 0
       ELSE IsFragmentSequence(meta_fragments)
    /\ (meta_status \in {STATUS_OPEN, STATUS_IN_RECOVERY} =>
          meta_last_entry = Unknown)
    /\ (meta_status = STATUS_CLOSED =>
          meta_last_entry \in 0..SendLimit)
    /\ DOMAIN b_entries = Bookies
    /\ \A bookie \in Bookies : b_entries[bookie] \subseteq EntryIds
    /\ DOMAIN b_fenced = Bookies
    /\ \A bookie \in Bookies : b_fenced[bookie] \in BOOLEAN
    /\ DOMAIN b_lac = Bookies
    /\ \A bookie \in Bookies : b_lac[bookie] \in 0..SendLimit
    /\ DOMAIN clients = Clients
    /\ \A cid \in Clients : IsClient(clients[cid])
    /\ \A msg \in messages : IsMessage(msg)
    /\ V1 = meta_status
    /\ V2 = meta_fragments
    /\ V3 = meta_last_entry
    /\ V4 = meta_version
    /\ V5 = b_entries
    /\ V6 = b_fenced
    /\ V7 = b_lac
    /\ V8 = clients
    /\ V9 = messages

TypeOK == O38

NoDivergenceBetweenClientAndMetaData ==
    \A cid \in Clients :
      clients[cid].version = meta_version =>
        /\ clients[cid].view_status = meta_status
        /\ clients[cid].view_fragments = meta_fragments
        /\ clients[cid].view_last_entry = meta_last_entry

EntryReadable(ensemble, entry_id) ==
    \A cohort \in Cohorts(ensemble, ReadQuorum) :
      \E bookie \in cohort : entry_id \in b_entries[bookie]

ApplicationAcked(entry_id) ==
    \E cid \in Clients : entry_id \in clients[cid].acked

ReplacementPreservesAcked(first_entry, new_ensemble) ==
    \A entry_id \in first_entry..SendLimit :
      ApplicationAcked(entry_id) =>
        EntryReadable(new_ensemble, entry_id)

RecoveryReplacementIsSafe(first_entry, new_ensemble) ==
    \A entry_id \in first_entry..SendLimit :
      (\E bookie \in Bookies : entry_id \in b_entries[bookie]) =>
        EntryReadable(new_ensemble, entry_id)

AllAckedEntriesAreReadable ==
    \A cid \in Clients :
      \A entry_id \in clients[cid].acked :
        /\ meta_status # Nil
        /\ entry_id <= IF meta_last_entry = Unknown
                       THEN SendLimit
                       ELSE meta_last_entry
        /\ EntryReadable(EnsembleForEntry(entry_id, meta_fragments), entry_id)

AliasInit ==
    /\ V1 = meta_status
    /\ V2 = meta_fragments
    /\ V3 = meta_last_entry
    /\ V4 = meta_version
    /\ V5 = b_entries
    /\ V6 = b_fenced
    /\ V7 = b_lac
    /\ V8 = clients
    /\ V9 = messages

AliasNext ==
    /\ V1' = meta_status'
    /\ V2' = meta_fragments'
    /\ V3' = meta_last_entry'
    /\ V4' = meta_version'
    /\ V5' = b_entries'
    /\ V6' = b_fenced'
    /\ V7' = b_lac'
    /\ V8' = clients'
    /\ V9' = messages'

Init ==
    /\ ParametersOK
    /\ meta_status = Nil
    /\ meta_fragments = <<>>
    /\ meta_last_entry = Unknown
    /\ meta_version = 0
    /\ b_entries = [bookie \in Bookies |-> {}]
    /\ b_fenced = [bookie \in Bookies |-> FALSE]
    /\ b_lac = [bookie \in Bookies |-> 0]
    /\ clients = [cid \in Clients |-> EmptyClient]
    /\ messages = {}
    /\ AliasInit

CreateLedgerCore(cid) ==
    /\ meta_status = Nil
    /\ clients[cid].status = Nil
    /\ \E ensemble \in Ensembles :
         LET fragments == <<Fragment(1, ensemble)>>
             new_client ==
               [clients[cid] EXCEPT
                  !.status = STATUS_OPEN,
                  !.view_status = STATUS_OPEN,
                  !.view_fragments = fragments,
                  !.view_last_entry = Unknown,
                  !.version = 1,
                  !.current_fragment = 1]
         IN  /\ meta_status' = STATUS_OPEN
             /\ meta_fragments' = fragments
             /\ meta_last_entry' = Unknown
             /\ meta_version' = 1
             /\ clients' = [clients EXCEPT ![cid] = new_client]
    /\ UNCHANGED <<b_entries, b_fenced, b_lac, messages>>

ClientCreatesLedger(cid) == CreateLedgerCore(cid) /\ AliasNext

SendAddCore(cid) ==
    LET c == clients[cid]
        entry == c.last_add_pushed + 1
        ensemble == EnsembleForEntry(entry, c.view_fragments)
        fragment_id == FragmentStartForEntry(entry, c.view_fragments)
        new_client ==
          [c EXCEPT
             !.pending = @ \cup {entry},
             !.targets[entry] = ensemble,
             !.op_fragments[entry] = fragment_id,
             !.recovery_ops = @ \ {entry},
             !.resend = @ \ {entry},
             !.ackers[entry] = {},
             !.confirmed = @ \ {entry},
             !.last_add_pushed = entry]
    IN  /\ c.status = STATUS_OPEN
        /\ c.view_status = STATUS_OPEN
        /\ c.last_add_pushed < SendLimit
        /\ Cardinality(c.pending) < InflightLimit
        /\ ensemble \in Ensembles
        /\ clients' = [clients EXCEPT ![cid] = new_client]
        /\ messages' = messages \cup
             AddRequests(cid, entry, ensemble, fragment_id, c.version,
                         FALSE, c.last_add_confirmed)
        /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                       meta_version, b_entries, b_fenced, b_lac>>

ClientSendsAddEntryRequests(cid) == SendAddCore(cid) /\ AliasNext

BookieAcceptsAddCore ==
    \E msg \in messages :
      /\ msg.kind = AddEntryRequestMessage
      /\ msg.entry \in EntryIds
      /\ (msg.recovery \/ ~b_fenced[msg.bookie])
      /\ b_entries' =
           [b_entries EXCEPT ![msg.bookie] = @ \cup {msg.entry}]
      /\ b_lac' =
           [b_lac EXCEPT ![msg.bookie] = MaxNat(@, msg.lac)]
      /\ messages' = (messages \ {msg}) \cup {AddResponse(msg, TRUE)}
      /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                     meta_version, b_fenced, clients>>

BookieAcceptsAdd == BookieAcceptsAddCore /\ AliasNext

BookieRejectsAddCore ==
    \E msg \in messages :
      /\ msg.kind = AddEntryRequestMessage
      /\ ~msg.recovery
      /\ b_fenced[msg.bookie]
      /\ messages' = (messages \ {msg}) \cup {AddResponse(msg, FALSE)}
      /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                     meta_version, b_entries, b_fenced, b_lac, clients>>

BookieRejectsAdd == BookieRejectsAddCore /\ AliasNext

BookieProcessesFenceCore ==
    \E msg \in messages :
      /\ msg.kind = FenceRequestMessage
      /\ b_fenced' = [b_fenced EXCEPT ![msg.bookie] = TRUE]
      /\ messages' =
           (messages \ {msg}) \cup {FenceResponse(msg, b_lac[msg.bookie])}
      /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                     meta_version, b_entries, b_lac, clients>>

BookieProcessesFence == BookieProcessesFenceCore /\ AliasNext

BookieProcessesReadCore ==
    \E msg \in messages :
      /\ msg.kind = ReadRequestMessage
      /\ b_fenced' = [b_fenced EXCEPT ![msg.bookie] = TRUE]
      /\ messages' =
           (messages \ {msg}) \cup
             {ReadResponse(msg,
                IF msg.entry \in b_entries[msg.bookie]
                THEN msg.entry ELSE NoSuchEntry)}
      /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                     meta_version, b_entries, b_lac, clients>>

BookieProcessesRead == BookieProcessesReadCore /\ AliasNext

ReceiveAddConfirmedCore(cid) ==
    \E msg \in messages :
      LET c == clients[cid]
          entry == msg.entry
          new_entry_ackers == c.ackers[entry] \cup {msg.bookie}
          new_confirmed ==
            IF Cardinality(new_entry_ackers) >= AckQuorum
            THEN c.confirmed \cup {entry}
            ELSE c.confirmed
          new_lac == ContiguousPrefix(new_confirmed)
          remaining_messages == messages \ {msg}
          new_messages ==
            IF new_lac > c.last_add_confirmed
            THEN WithoutAddMessages(remaining_messages, cid,
                                    1..new_lac, c.version)
            ELSE remaining_messages
          write_completed ==
            /\ c.status = STATUS_IN_RECOVERY
            /\ entry \in c.recovery_ops
            /\ entry <= new_lac
          new_client ==
            [c EXCEPT
               !.ackers[entry] = new_entry_ackers,
               !.confirmed = new_confirmed,
               !.acked = 1..new_lac,
               !.last_add_confirmed = new_lac,
               !.pending = @ \ (1..new_lac),
               !.resend = @ \ (1..new_lac),
               !.recovery_ops = @ \ (1..new_lac),
               !.recovery_phase =
                   IF write_completed THEN "reading" ELSE @,
               !.recovery_entry =
                   IF write_completed THEN entry + 1 ELSE @,
               !.read_responders =
                   IF write_completed THEN {} ELSE @,
               !.read_positive =
                   IF write_completed THEN {} ELSE @,
               !.read_negative =
                   IF write_completed THEN {} ELSE @,
               !.read_result =
                   IF write_completed THEN Unknown ELSE @,
               !.write_value =
                   IF write_completed THEN Unknown ELSE @]
      IN  /\ msg.kind = AddEntryResponseMessage
          /\ msg.result = OK
          /\ msg.client = cid
          /\ c.status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
          /\ entry \in c.pending
          /\ msg.version = c.version
          /\ msg.bookie \in c.targets[entry]
          /\ msg.recovery = (entry \in c.recovery_ops)
          /\ clients' = [clients EXCEPT ![cid] = new_client]
          /\ messages' = new_messages
          /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                         meta_version, b_entries, b_fenced, b_lac>>

ClientReceivesAddConfirmedResponse(cid) ==
    ReceiveAddConfirmedCore(cid) /\ AliasNext

ReceiveAddFencedCore(cid) ==
    \E msg \in messages :
      LET c == clients[cid]
      IN  /\ msg.kind = AddEntryResponseMessage
          /\ msg.result = NoSuchEntry
          /\ msg.client = cid
          /\ c.status = STATUS_OPEN
          /\ msg.entry \in c.pending
          /\ msg.version = c.version
          /\ msg.bookie \in c.targets[msg.entry]
          /\ ~msg.recovery
          /\ clients' =
               [clients EXCEPT ![cid].needs_change = TRUE]
          /\ messages' = messages \ {msg}
          /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                         meta_version, b_entries, b_fenced, b_lac>>

ClientReceivesAddFencedResponse(cid) ==
    ReceiveAddFencedCore(cid) /\ AliasNext

AllPendingRequestsAreOutstanding(cid, c, pending_entries) ==
    \A entry \in pending_entries :
      \A bookie \in c.targets[entry] :
        \E msg \in messages :
          /\ msg.kind = AddEntryRequestMessage
          /\ msg.client = cid
          /\ msg.bookie = bookie
          /\ msg.entry = entry
          /\ msg.version = c.version

ChangeEnsembleCore(cid) ==
    LET c == clients[cid]
        first_entry == MinOf(c.pending)
        old_ensemble == c.targets[first_entry]
        affected == {entry \in c.pending : entry >= first_entry}
    IN  /\ c.status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
        /\ c.pending # {}
        /\ first_entry \notin c.changed
        /\ (c.needs_change \/
             AllPendingRequestsAreOutstanding(cid, c, affected))
        /\ c.version = meta_version
        /\ ((c.status = STATUS_OPEN /\ meta_status = STATUS_OPEN) \/
             (c.status = STATUS_IN_RECOVERY /\
              meta_status = STATUS_IN_RECOVERY))
        /\ \E new_ensemble \in ReplacementEnsembles(old_ensemble) :
             /\ ReplacementPreservesAcked(first_entry, new_ensemble)
             /\ (c.status # STATUS_IN_RECOVERY \/
                  RecoveryReplacementIsSafe(first_entry, new_ensemble))
             /\ LET new_fragments ==
                   PutLastFragment(meta_fragments, first_entry, new_ensemble)
                 new_client ==
                   [c EXCEPT
                      !.view_fragments = new_fragments,
                      !.version = meta_version + 1,
                      !.current_fragment = Len(new_fragments),
                      !.targets =
                          [entry \in EntryIds |->
                            IF entry \in affected
                            THEN new_ensemble ELSE c.targets[entry]],
                      !.op_fragments =
                          [entry \in EntryIds |->
                            IF entry \in affected
                            THEN first_entry ELSE c.op_fragments[entry]],
                      !.ackers =
                          [entry \in EntryIds |->
                            IF entry \in affected
                            THEN {} ELSE c.ackers[entry]],
                      !.confirmed = @ \ affected,
                      !.resend = @ \cup affected,
                      !.needs_change = FALSE,
                      !.changed = @ \cup {first_entry}]
                IN  /\ meta_fragments' = new_fragments
                    /\ meta_version' = meta_version + 1
                    /\ clients' = [clients EXCEPT ![cid] = new_client]
                    /\ messages' =
                         WithoutAddMessages(messages, cid, affected,
                                            c.version)
        /\ UNCHANGED <<meta_status, meta_last_entry, b_entries,
                       b_fenced, b_lac>>

ClientChangesEnsemble(cid) == ChangeEnsembleCore(cid) /\ AliasNext

ResendPendingCore(cid) ==
    \E entry \in clients[cid].resend :
      LET c == clients[cid]
          recovery == entry \in c.recovery_ops
          new_client == [c EXCEPT !.resend = @ \ {entry}]
      IN  /\ c.status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
          /\ clients' = [clients EXCEPT ![cid] = new_client]
          /\ messages' = messages \cup
               AddRequests(cid, entry, c.targets[entry],
                           c.op_fragments[entry], c.version, recovery,
                           c.last_add_confirmed)
          /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                         meta_version, b_entries, b_fenced, b_lac>>

ClientResendsPendingAddOp(cid) == ResendPendingCore(cid) /\ AliasNext

CloseLedgerSuccessCore(cid) ==
    LET c == clients[cid]
        new_version == meta_version + 1
        new_client ==
          [c EXCEPT
             !.status = STATUS_CLOSED,
             !.view_status = STATUS_CLOSED,
             !.view_last_entry = c.last_add_confirmed,
             !.version = new_version,
             !.recovery_phase = "none"]
    IN  /\ c.status = STATUS_OPEN
        /\ c.view_status = STATUS_OPEN
        /\ c.version = meta_version
        /\ meta_status = STATUS_OPEN
        /\ c.pending = {}
        /\ c.last_add_pushed = c.last_add_confirmed
        /\ meta_status' = STATUS_CLOSED
        /\ meta_last_entry' = c.last_add_confirmed
        /\ meta_version' = new_version
        /\ clients' = [clients EXCEPT ![cid] = new_client]
        /\ UNCHANGED <<meta_fragments, b_entries, b_fenced, b_lac,
                       messages>>

ClientClosesLedgerSuccess(cid) == CloseLedgerSuccessCore(cid) /\ AliasNext

CloseLedgerFailCore(cid) ==
    LET c == clients[cid]
        failed_status ==
          IF c.status = STATUS_IN_RECOVERY
          THEN RECOVERY_ABORTED ELSE CLIENT_WITHDRAWN
    IN  /\ c.status \in {STATUS_OPEN, STATUS_IN_RECOVERY}
        /\ (c.version # meta_version \/
             (c.status = STATUS_OPEN /\ meta_status # STATUS_OPEN) \/
             (c.status = STATUS_IN_RECOVERY /\
              meta_status # STATUS_IN_RECOVERY))
        /\ clients' =
             [clients EXCEPT
                ![cid].status = failed_status,
                ![cid].recovery_phase = "none"]
        /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                       meta_version, b_entries, b_fenced, b_lac, messages>>

ClientClosesLedgerFail(cid) == CloseLedgerFailCore(cid) /\ AliasNext

StartRecoveryCore(cid) ==
    LET new_version == meta_version + 1
        ensemble == meta_fragments[Len(meta_fragments)].ensemble
        fragment_id == meta_fragments[Len(meta_fragments)].first
        c == clients[cid]
        new_client ==
          [c EXCEPT
             !.status = STATUS_IN_RECOVERY,
             !.view_status = STATUS_IN_RECOVERY,
             !.view_fragments = meta_fragments,
             !.view_last_entry = meta_last_entry,
             !.version = new_version,
             !.current_fragment = Len(meta_fragments),
             !.pending = {},
             !.recovery_ops = {},
             !.resend = {},
             !.last_add_pushed = 0,
             !.last_add_confirmed = 0,
             !.ackers = EmptyAckers,
             !.confirmed = {},
             !.acked = {},
             !.fence_responders = {},
             !.fence_lacs = EmptyLacs,
             !.recovery_phase = "fencing",
             !.recovery_entry = 1,
             !.read_responders = {},
             !.read_positive = {},
             !.read_negative = {},
             !.read_result = Unknown,
             !.write_value = Unknown,
             !.needs_change = FALSE,
             !.changed = {}]
    IN  /\ meta_status = STATUS_OPEN
        /\ c.status = Nil
        /\ meta_status' = STATUS_IN_RECOVERY
        /\ meta_version' = new_version
        /\ clients' = [clients EXCEPT ![cid] = new_client]
        /\ messages' = messages \cup
             FenceRequests(cid, ensemble, fragment_id, new_version)
        /\ UNCHANGED <<meta_fragments, meta_last_entry, b_entries,
                       b_fenced, b_lac>>

ClientStartsRecovery(cid) == StartRecoveryCore(cid) /\ AliasNext

ReceiveFenceResponseCore(cid) ==
    \E msg \in messages :
      LET c == clients[cid]
          responders == c.fence_responders \cup {msg.bookie}
          lacs == [c.fence_lacs EXCEPT ![msg.bookie] = msg.lac]
          observed_lacs == {lacs[bookie] : bookie \in responders}
          observed_max == MaxOf(observed_lacs)
          enough == Cardinality(responders) >= ReadQuorum
          new_client ==
            [c EXCEPT
               !.fence_responders = responders,
               !.fence_lacs = lacs,
               !.last_add_pushed = IF enough THEN observed_max ELSE @,
               !.last_add_confirmed = IF enough THEN observed_max ELSE @,
               !.confirmed =
                   IF enough THEN @ \cup (1..observed_max) ELSE @,
               !.acked =
                   IF enough THEN 1..observed_max ELSE @,
               !.recovery_phase = IF enough THEN "reading" ELSE @,
               !.recovery_entry =
                   IF enough THEN observed_max + 1 ELSE @]
          remaining_messages == messages \ {msg}
          new_messages ==
            IF enough
            THEN WithoutFenceMessages(remaining_messages, cid, c.version)
            ELSE remaining_messages
      IN  /\ c.status = STATUS_IN_RECOVERY
          /\ c.recovery_phase = "fencing"
          /\ msg.kind = FenceResponseMessage
          /\ msg.client = cid
          /\ msg.version = c.version
          /\ msg.bookie \notin c.fence_responders
          /\ clients' = [clients EXCEPT ![cid] = new_client]
          /\ messages' = new_messages
          /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                         meta_version, b_entries, b_fenced, b_lac>>

ClientReceivesFencingReadLacResponse(cid) ==
    ReceiveFenceResponseCore(cid) /\ AliasNext

SendRecoveryReadCore(cid) ==
    LET c == clients[cid]
        entry == c.recovery_entry
        ensemble == EnsembleForEntry(entry, c.view_fragments)
        fragment_id == FragmentStartForEntry(entry, c.view_fragments)
        new_client ==
          [c EXCEPT
             !.recovery_phase = "read_wait",
             !.read_responders = {},
             !.read_positive = {},
             !.read_negative = {},
             !.read_result = NeedMoreResponses,
             !.write_value = Unknown]
    IN  /\ c.status = STATUS_IN_RECOVERY
        /\ c.recovery_phase = "reading"
        /\ entry \in RecoveryEntryIds
        /\ ensemble \in Ensembles
        /\ clients' = [clients EXCEPT ![cid] = new_client]
        /\ messages' = messages \cup
             ReadRequests(cid, entry, ensemble, fragment_id, c.version)
        /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                       meta_version, b_entries, b_fenced, b_lac>>

ClientSendsRecoveryReadRequests(cid) ==
    SendRecoveryReadCore(cid) /\ AliasNext

ReceiveRecoveryReadCore(cid) ==
    \E msg \in messages :
      LET c == clients[cid]
          responders == c.read_responders \cup {msg.bookie}
          positive ==
            IF msg.value = c.recovery_entry
            THEN c.read_positive \cup {msg.bookie}
            ELSE c.read_positive
          negative ==
            IF msg.value = NoSuchEntry
            THEN c.read_negative \cup {msg.bookie}
            ELSE c.read_negative
          found == positive # {}
          absent == ~found /\ Cardinality(negative) >= ReadQuorum
          new_client ==
            [c EXCEPT
               !.read_responders = responders,
               !.read_positive = positive,
               !.read_negative = negative,
               !.read_result =
                   IF found THEN OK
                   ELSE IF absent THEN NoSuchEntry ELSE NeedMoreResponses,
               !.write_value =
                   IF found THEN c.recovery_entry ELSE Unknown,
               !.recovery_phase =
                   IF found THEN "writing"
                   ELSE IF absent THEN "closing" ELSE @]
          remaining_messages == messages \ {msg}
          new_messages ==
            IF found \/ absent
            THEN WithoutReadMessages(remaining_messages, cid,
                                     c.recovery_entry, c.version)
            ELSE remaining_messages
      IN  /\ c.status = STATUS_IN_RECOVERY
          /\ c.recovery_phase = "read_wait"
          /\ msg.kind = ReadResponseMessage
          /\ msg.client = cid
          /\ msg.entry = c.recovery_entry
          /\ msg.version = c.version
          /\ msg.bookie \notin c.read_responders
          /\ msg.bookie \in
               EnsembleForEntry(c.recovery_entry, c.view_fragments)
          /\ msg.value \in {c.recovery_entry, NoSuchEntry}
          /\ clients' = [clients EXCEPT ![cid] = new_client]
          /\ messages' = new_messages
          /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                         meta_version, b_entries, b_fenced, b_lac>>

ClientReceivesRecoveryReadResponse(cid) ==
    ReceiveRecoveryReadCore(cid) /\ AliasNext

WriteBackEntryCore(cid) ==
    LET c == clients[cid]
        entry == c.recovery_entry
        ensemble == EnsembleForEntry(entry, c.view_fragments)
        fragment_id == FragmentStartForEntry(entry, c.view_fragments)
        new_client ==
          [c EXCEPT
             !.pending = @ \cup {entry},
             !.targets[entry] = ensemble,
             !.op_fragments[entry] = fragment_id,
             !.recovery_ops = @ \cup {entry},
             !.resend = @ \ {entry},
             !.ackers[entry] = {},
             !.confirmed = @ \ {entry},
             !.last_add_pushed = MaxNat(@, entry),
             !.recovery_phase = "write_wait"]
    IN  /\ c.status = STATUS_IN_RECOVERY
        /\ c.recovery_phase = "writing"
        /\ c.write_value = entry
        /\ entry \in EntryIds
        /\ clients' = [clients EXCEPT ![cid] = new_client]
        /\ messages' = messages \cup
             AddRequests(cid, entry, ensemble, fragment_id, c.version,
                         TRUE, c.last_add_confirmed)
        /\ UNCHANGED <<meta_status, meta_fragments, meta_last_entry,
                       meta_version, b_entries, b_fenced, b_lac>>

ClientWritesBackEntry(cid) == WriteBackEntryCore(cid) /\ AliasNext

RecoveryCloseCore(cid) ==
    LET c == clients[cid]
        final_entry == c.recovery_entry - 1
        new_version == meta_version + 1
        new_client ==
          [c EXCEPT
             !.status = STATUS_CLOSED,
             !.view_status = STATUS_CLOSED,
             !.view_last_entry = final_entry,
             !.version = new_version,
             !.recovery_phase = "none",
             !.read_result = NoSuchEntry]
    IN  /\ c.status = STATUS_IN_RECOVERY
        /\ c.recovery_phase = "closing"
        /\ c.version = meta_version
        /\ meta_status = STATUS_IN_RECOVERY
        /\ final_entry = c.last_add_confirmed
        /\ meta_status' = STATUS_CLOSED
        /\ meta_last_entry' = final_entry
        /\ meta_version' = new_version
        /\ clients' = [clients EXCEPT ![cid] = new_client]
        /\ UNCHANGED <<meta_fragments, b_entries, b_fenced, b_lac,
                       messages>>

RecoveryClientClosesLedger(cid) == RecoveryCloseCore(cid) /\ AliasNext

Liveness ==
    <> (\A cid \in Clients :
          ~(clients[cid].status \in
            {STATUS_OPEN, STATUS_IN_RECOVERY}))

(* The O names expose the complete task interface. *)
O1(c, entry_id, bookie) ==
    bookie \in c.ackers[entry_id]
O2 == ParametersOK
O3 == MetadataStatuses
O4 == ClientStatuses
O5(c, recovery) ==
    IF recovery THEN c.status = STATUS_IN_RECOVERY
    ELSE c.status = STATUS_OPEN
O6 == Ensembles
O7(ensemble, entry_id) == EntryReadable(ensemble, entry_id)
O8 == NoDivergenceBetweenClientAndMetaData
O9 == AllAckedEntriesAreReadable
O10 == NaturalVars
O11(fragment_id, fragments) == fragments[fragment_id].ensemble
O12(entry_id, fragments) == FragmentIndex(entry_id, fragments)
O13(c, entry, ensemble, recovery) ==
    [entry |-> entry,
     ensemble |-> ensemble,
     recovery |-> recovery,
     lac |-> c.last_add_confirmed]
O14(add_entry_msg, success) == AddResponse(add_entry_msg, success)
O15(c, ensemble) ==
    AddRequests(CHOOSE cid \in Clients : clients[cid] = c,
                c.last_add_pushed, ensemble,
                FragmentStartForEntry(c.last_add_pushed, c.view_fragments),
                c.version, FALSE, c.last_add_confirmed)
O16(msg) == msg.kind = AddEntryRequestMessage
O17(msg) == msg.kind = AddEntryResponseMessage
O18(c, entry_id, ensemble) ==
    entry_id \in c.pending /\ c.targets[entry_id] = ensemble
O19(s, cohort_size) == Cohorts(s, cohort_size)
O20(cid) == clients[cid]
O21(confirmed) == ContiguousPrefix(confirmed)
O22(c, confirmed, lac) ==
    [c EXCEPT !.confirmed = confirmed,
              !.last_add_confirmed = lac,
              !.acked = 1..lac]
O23(op, curr_fragment) == op.fragment = curr_fragment
O24 == meta_status
O25 == meta_fragments
O26 == meta_version
O27(c) == c.status = STATUS_IN_RECOVERY
O28(c, msg, responses) ==
    responses \cup {msg.bookie}
O29(c, op) == op.entry \in c.pending
O30 == ReadQuorum
O31 == b_entries
O32 == b_fenced
O33(c, responses) == Cardinality(responses) >= ReadQuorum
O34 == messages
O35(include_bookies, exclude_bookies) ==
    {ensemble \in Ensembles :
       include_bookies \subseteq ensemble /\
       ensemble \cap exclude_bookies = {}}
O36(c, pending_op) == pending_op.entry \in c.pending
O37 == Liveness
O39(c, first_entry_id, new_ensemble) ==
    [c EXCEPT
       !.view_fragments =
           PutLastFragment(@, first_entry_id, new_ensemble)]
O40 == NoDivergenceBetweenClientAndMetaData
O41 == AllAckedEntriesAreReadable

(* The A names map to the same state transitions. *)
A1 == \E cid \in Clients : ClientCreatesLedger(cid)
A2 == BookieAcceptsAdd
A3 == BookieRejectsAdd
A4 == BookieProcessesFence \/ BookieProcessesRead
A5(c, recovery) ==
    \E cid \in Clients :
      /\ clients[cid] = c
      /\ IF recovery
         THEN ClientWritesBackEntry(cid)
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
      /\ clients[cid].pending # {}
      /\ include_bookies \subseteq clients[cid].targets[MinOf(clients[cid].pending)]
      /\ exclude_bookies \subseteq Bookies
      /\ ClientChangesEnsemble(cid)
A20 == BookieAcceptsAdd
A21 == BookieRejectsAdd
A22(c, msg, responses) ==
    \E cid \in Clients :
      /\ clients[cid] = c
      /\ msg \in messages
      /\ responses \subseteq Bookies
      /\ ClientReceivesAddConfirmedResponse(cid)
A23(c, msg, responses) ==
    \E cid \in Clients :
      /\ clients[cid] = c
      /\ msg \in messages
      /\ responses \subseteq Bookies
      /\ ClientReceivesFencingReadLacResponse(cid)
A24(c, msg, responses) ==
    \E cid \in Clients :
      /\ clients[cid] = c
      /\ msg \in messages
      /\ responses \subseteq Bookies
      /\ ClientReceivesRecoveryReadResponse(cid)
A25(c, is_recovery) ==
    \E cid \in Clients :
      /\ clients[cid] = c
      /\ IF is_recovery
         THEN ClientReceivesAddConfirmedResponse(cid)
         ELSE ClientReceivesAddConfirmedResponse(cid)
A26(cid) == RecoveryClientClosesLedger(cid)
A27(cid) == ClientStartsRecovery(cid)
A28(cid) == ClientSendsRecoveryReadRequests(cid)
A29(cid) == ClientReceivesRecoveryReadResponse(cid)
A30(c, is_recovery) == A25(c, is_recovery)
A31(c, entry) ==
    \E cid \in Clients :
      /\ clients[cid] = c
      /\ entry = c.recovery_entry
      /\ ClientWritesBackEntry(cid)
A32(ensemble, include_bookies, exclude_bookies) ==
    /\ ensemble \in Ensembles
    /\ include_bookies \subseteq ensemble
    /\ ensemble \cap exclude_bookies = {}
    /\ UNCHANGED vars

Next ==
    \/ \E cid \in Clients : ClientCreatesLedger(cid)
    \/ \E cid \in Clients : ClientSendsAddEntryRequests(cid)
    \/ BookieAcceptsAdd
    \/ BookieRejectsAdd
    \/ \E cid \in Clients : ClientReceivesAddConfirmedResponse(cid)
    \/ \E cid \in Clients : ClientReceivesAddFencedResponse(cid)
    \/ \E cid \in Clients : ClientChangesEnsemble(cid)
    \/ \E cid \in Clients : ClientResendsPendingAddOp(cid)
    \/ \E cid \in Clients : ClientClosesLedgerSuccess(cid)
    \/ \E cid \in Clients : ClientClosesLedgerFail(cid)
    \/ \E cid \in Clients : ClientStartsRecovery(cid)
    \/ BookieProcessesFence
    \/ \E cid \in Clients : ClientReceivesFencingReadLacResponse(cid)
    \/ \E cid \in Clients : ClientSendsRecoveryReadRequests(cid)
    \/ BookieProcessesRead
    \/ \E cid \in Clients : ClientReceivesRecoveryReadResponse(cid)
    \/ \E cid \in Clients : ClientWritesBackEntry(cid)
    \/ \E cid \in Clients : RecoveryClientClosesLedger(cid)

Spec == Init /\ [][Next]_vars

Symmetry == Permutations(Bookies) \cup Permutations(Clients)

=============================================================================
