------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS RwTxRequest, RwTxResponse, RoTxRequest, RoTxResponse,
          TxStatusReceived, CommittedStatus, InvalidStatus,
          FirstBranch, HistoryLimit, ViewLimit

VARIABLES V1, V2

vars == <<V1, V2>>

NoTxn == 0
NoStatus == "no-status"
NoTxId == <<0, 0>>
NoEntry == [view |-> 0, tx |-> NoTxn]

Entry(view, txn) == [view |-> view, tx |-> txn]

LedgerEntryShape == [view : Nat, tx : Nat]

TxIdOK(id) ==
  /\ id \in Seq(Nat)
  /\ DOMAIN id = 1..2
  /\ \A i \in DOMAIN id : id[i] > 0

EventShape ==
  [kind : {RwTxRequest, RwTxResponse, RoTxRequest, RoTxResponse,
           TxStatusReceived},
   request : Nat,
   txid : Seq(Nat),
   prefix : Seq(LedgerEntryShape),
   status : {CommittedStatus, InvalidStatus, NoStatus}]

RequestEvent(txn) ==
  [kind |-> RwTxRequest,
   request |-> txn,
   txid |-> NoTxId,
   prefix |-> <<>>,
   status |-> NoStatus]

ResponseEvent(txn, id, observed) ==
  [kind |-> RwTxResponse,
   request |-> txn,
   txid |-> id,
   prefix |-> observed,
   status |-> NoStatus]

StatusEvent(txn, id, result) ==
  [kind |-> TxStatusReceived,
   request |-> txn,
   txid |-> id,
   prefix |-> <<>>,
   status |-> result]

IsRequest(e) == e.kind = RwTxRequest
IsResponse(e) == e.kind = RwTxResponse
IsStatus(e) == e.kind = TxStatusReceived

EventTypeOK(e) ==
  /\ e \in EventShape
  /\ (e.kind = RwTxRequest =>
        /\ e.request > 0
        /\ e.txid = NoTxId
        /\ e.prefix = <<>>
        /\ e.status = NoStatus)
  /\ (e.kind = RwTxResponse =>
        /\ e.request > 0
        /\ TxIdOK(e.txid)
        /\ e.status = NoStatus)
  /\ (e.kind = TxStatusReceived =>
        /\ e.request > 0
        /\ TxIdOK(e.txid)
        /\ e.prefix = <<>>
        /\ e.status \in {CommittedStatus, InvalidStatus})
  /\ (e.kind = RoTxRequest =>
        /\ e.request > 0
        /\ e.txid = NoTxId
        /\ e.prefix = <<>>
        /\ e.status = NoStatus)
  /\ (e.kind = RoTxResponse =>
        /\ e.request > 0
        /\ TxIdOK(e.txid)
        /\ e.status = NoStatus)

LedgerEntryTypeOK(entry, branch) ==
  /\ entry \in LedgerEntryShape
  /\ entry.view \in 1..branch

LedgerTypeOK ==
  /\ V2 \in Seq(Seq(LedgerEntryShape))
  /\ Len(V2) >= FirstBranch
  /\ \A branch \in DOMAIN V2 :
       \A position \in DOMAIN V2[branch] :
         LedgerEntryTypeOK(V2[branch][position], branch)

V1TypeOK ==
  /\ V1 \in Seq(EventShape)
  /\ \A i \in DOMAIN V1 : EventTypeOK(V1[i])

TypeOK == V1TypeOK /\ LedgerTypeOK

PrefixOf(left, right) ==
  /\ Len(left) <= Len(right)
  /\ left = SubSeq(right, 1, Len(left))

CompatiblePrefixes(left, right) ==
  PrefixOf(left, right) \/ PrefixOf(right, left)

LedgersMonoProp ==
  \A branch \in DOMAIN V2 :
    \A earlier \in DOMAIN V2[branch] :
      \A later \in DOMAIN V2[branch] :
        earlier < later =>
          V2[branch][earlier].view <= V2[branch][later].view

RequestedIds ==
  {V1[i].request :
     i \in {j \in DOMAIN V1 : IsRequest(V1[j])}}

LedgerTransactions(branch) ==
  {V2[branch][position].tx :
     position \in {p \in DOMAIN V2[branch] :
                     V2[branch][p].tx # NoTxn}}

ExecutedIds ==
  UNION {LedgerTransactions(branch) : branch \in DOMAIN V2}

RespondedIds ==
  {V1[i].request :
     i \in {j \in DOMAIN V1 : IsResponse(V1[j])}}

ResponseEvents ==
  {V1[i] : i \in {j \in DOMAIN V1 : IsResponse(V1[j])}}

HasStatus(id, result) ==
  \E i \in DOMAIN V1 :
    /\ IsStatus(V1[i])
    /\ V1[i].txid = id
    /\ V1[i].status = result

CommittedIds ==
  {response.txid :
     response \in {candidate \in ResponseEvents :
                    HasStatus(candidate.txid, CommittedStatus)}}

InvalidIds ==
  {response.txid :
     response \in {candidate \in ResponseEvents :
                    HasStatus(candidate.txid, InvalidStatus)}}

HasInvalidStatus(id) == HasStatus(id, InvalidStatus)
HasCommittedStatus(id) == HasStatus(id, CommittedStatus)

HeadEntry(response) ==
  LET head == Len(V2) IN
  IF response.txid[2] \in DOMAIN V2[head]
  THEN V2[head][response.txid[2]]
  ELSE NoEntry

HeadContains(response) ==
  HeadEntry(response) = Entry(response.txid[1], response.request)

ObservedPrefix(branch, position) == SubSeq(V2[branch], 1, position - 1)

CommittedNeverInvalid == CommittedIds \cap InvalidIds = {}
InvalidNeverCommitted == InvalidIds \cap CommittedIds = {}

CommittedObservationsCompatible ==
  \A left \in ResponseEvents :
    \A right \in ResponseEvents :
      (HasCommittedStatus(left.txid) /\
       HasCommittedStatus(right.txid)) =>
        CompatiblePrefixes(left.prefix, right.prefix)

ViewChangesRetainCommitted ==
  \A response \in ResponseEvents :
    HasCommittedStatus(response.txid) => HeadContains(response)

ExternalHistoryInvariants ==
  /\ CommittedNeverInvalid
  /\ InvalidNeverCommitted
  /\ CommittedObservationsCompatible
  /\ ViewChangesRetainCommitted

Init ==
  /\ V1 = <<>>
  /\ V2 = [branch \in 1..FirstBranch |-> <<>>]

RwTxRequestAction ==
  LET txn == Cardinality(RequestedIds) + 1 IN
  /\ V1' = Append(V1, RequestEvent(txn))
  /\ UNCHANGED V2

RwTxExecuteAction ==
  \E txn \in RequestedIds \ ExecutedIds :
    \E branch \in DOMAIN V2 :
      /\ V1' = V1
      /\ V2' = [V2 EXCEPT ![branch] = Append(@, Entry(branch, txn))]

RwTxResponseAction ==
  \E txn \in ExecutedIds \ RespondedIds :
    \E branch \in DOMAIN V2 :
      \E position \in DOMAIN V2[branch] :
        /\ V2[branch][position] = Entry(branch, txn)
        /\ V1' = Append(V1,
                 ResponseEvent(txn, <<branch, position>>,
                               ObservedPrefix(branch, position)))
        /\ UNCHANGED V2

StatusCommittedResponseAction ==
  \E response \in ResponseEvents :
    /\ HeadContains(response)
    /\ ~HasInvalidStatus(response.txid)
    /\ V1' = Append(V1,
             StatusEvent(response.request, response.txid, CommittedStatus))
    /\ UNCHANGED V2

AppendOtherTxnAction ==
  LET branch == Len(V2) IN
  /\ V1' = V1
  /\ V2' = [V2 EXCEPT ![branch] = Append(@, Entry(branch, NoTxn))]

CommittedPrefixLength ==
  IF CommittedIds = {}
  THEN 0
  ELSE CHOOSE length \in {id[2] : id \in CommittedIds} :
         \A other \in {id[2] : id \in CommittedIds} : other <= length

BranchHasCommittedPrefix(branch, length) ==
  /\ length \in 0..Len(V2[branch])
  /\ \A response \in ResponseEvents :
       (HasCommittedStatus(response.txid) =>
          /\ response.txid[2] <= length
          /\ V2[branch][response.txid[2]] =
               Entry(response.txid[1], response.request))
  /\ \A position \in 1..CommittedPrefixLength :
       V2[branch][position] = V2[Len(V2)][position]

TruncateLedgerAction ==
  \E branch \in DOMAIN V2 :
    \E length \in 0..Len(V2[branch]) :
      /\ length >= CommittedPrefixLength
      /\ BranchHasCommittedPrefix(branch, length)
      /\ V1' = V1
      /\ V2' = Append(V2, SubSeq(V2[branch], 1, length))

StatusInvalidResponseAction ==
  \E response \in ResponseEvents :
    /\ ~HeadContains(response)
    /\ ~HasCommittedStatus(response.txid)
    /\ V1' = Append(V1,
             StatusEvent(response.request, response.txid, InvalidStatus))
    /\ UNCHANGED V2

LedgerPositions(branch, ledgers) ==
  {<<branch, position>> : position \in DOMAIN ledgers[branch]}

LedgerHistoryLength(ledgers) ==
  Cardinality(UNION
    {LedgerPositions(branch, ledgers) : branch \in DOMAIN ledgers})

LedgerWithinHistoryLimit(ledgers) ==
  /\ \A branch \in DOMAIN ledgers : Len(ledgers[branch]) <= HistoryLimit
  /\ LedgerHistoryLength(ledgers) <= HistoryLimit

MCRwTxExecuteAction ==
  /\ RwTxExecuteAction
  /\ LedgerWithinHistoryLimit(V2')

MCAppendOtherTxnAction ==
  /\ AppendOtherTxnAction
  /\ LedgerWithinHistoryLimit(V2')

MCTruncateLedgerAction ==
  /\ Len(V2) < ViewLimit
  /\ TruncateLedgerAction
  /\ LedgerWithinHistoryLimit(V2')

MCStatusInvalidResponseAction ==
  /\ Len(V1) < HistoryLimit
  /\ StatusInvalidResponseAction

MCNextMultiNodeAction ==
  \/ /\ Len(V1) < HistoryLimit
     /\ RwTxRequestAction
  \/ MCRwTxExecuteAction
  \/ /\ Len(V1) < HistoryLimit
     /\ RwTxResponseAction
  \/ /\ Len(V1) < HistoryLimit
     /\ StatusCommittedResponseAction
  \/ MCAppendOtherTxnAction
  \/ MCTruncateLedgerAction
  \/ MCStatusInvalidResponseAction

Next == MCNextMultiNodeAction

MCSpecMultiNode == Init /\ [][MCNextMultiNodeAction]_vars
Spec == MCSpecMultiNode

O1 == MCNextMultiNodeAction
O2 == TRUE
O3 == TypeOK /\ LedgersMonoProp
O4 == ExternalHistoryInvariants

=============================================================================
