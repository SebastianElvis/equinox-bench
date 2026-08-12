------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences, FiniteSets

\* This module models the client trace and the ledger branches of a CCF service.
\* A ledger entry is <<view>> for an unrelated entry.
\* A ledger entry is <<view, transaction>> for a read-write transaction.

CONSTANTS RwTxRequest, RwTxResponse, RoTxRequest, RoTxResponse,
          TxStatusReceived, CommittedStatus, InvalidStatus,
          FirstBranch, HistoryLimit, ViewLimit

VARIABLES V1, V2

vars == <<V1, V2>>

TxIdType == Nat \X Nat

TxEntry(view, tx) == <<view, tx>>
OtherEntry(view) == <<view>>

LedgerEntryType ==
    {OtherEntry(view) : view \in Nat}
    \cup {TxEntry(view, tx) : view \in Nat, tx \in Nat}

RwRequest(tx) == <<RwTxRequest, tx>>
RwResponse(tx, observed, txid) ==
    <<RwTxResponse, tx, observed, txid>>
StatusResponse(txid, status) ==
    <<TxStatusReceived, txid, status>>

RoRequest(tx) == <<RoTxRequest, tx>>
RoResponse(tx, observed) == <<RoTxResponse, tx, observed>>

RwRequestType == {RwRequest(tx) : tx \in Nat}
RwResponseType ==
    {RwResponse(tx, observed, txid) : tx \in Nat,
                                      observed \in Seq(Nat),
                                      txid \in TxIdType}
StatusResponseType ==
    {StatusResponse(txid, status) : txid \in TxIdType,
                                      status \in {CommittedStatus, InvalidStatus}}
RoRequestType == {RoRequest(tx) : tx \in Nat}
RoResponseType ==
    {RoResponse(tx, observed) : tx \in Nat, observed \in Seq(Nat)}

EventType == RwRequestType \cup RwResponseType \cup StatusResponseType
             \cup RoRequestType \cup RoResponseType

IsRwRequest(event) ==
    IF Len(event) = 2
    THEN /\ event[1] = RwTxRequest
         /\ event[2] \in Nat
    ELSE FALSE

IsRwResponse(event) ==
    IF Len(event) = 4
    THEN /\ event[1] = RwTxResponse
         /\ event[2] \in Nat
         /\ event[3] \in Seq(Nat)
         /\ event[4] \in TxIdType
    ELSE FALSE

IsStatusResponse(event) ==
    IF Len(event) = 3
    THEN /\ event[1] = TxStatusReceived
         /\ event[2] \in TxIdType
         /\ event[3] \in {CommittedStatus, InvalidStatus}
    ELSE FALSE

IsRoRequest(event) ==
    IF Len(event) = 2
    THEN /\ event[1] = RoTxRequest
         /\ event[2] \in Nat
    ELSE FALSE

IsRoResponse(event) ==
    IF Len(event) = 3
    THEN /\ event[1] = RoTxResponse
         /\ event[2] \in Nat
         /\ event[3] \in Seq(Nat)
    ELSE FALSE

EventOK(event) ==
    IsRwRequest(event) \/ IsRwResponse(event) \/ IsStatusResponse(event)
    \/ IsRoRequest(event) \/ IsRoResponse(event)
IsCommittedStatus(event) ==
    IsStatusResponse(event) /\ event[3] = CommittedStatus
IsInvalidStatus(event) ==
    IsStatusResponse(event) /\ event[3] = InvalidStatus

RequestTransaction(event) == event[2]
ResponseTransaction(event) == event[2]
ResponseObserved(event) == event[3]
ResponseId(event) == event[4]
StatusId(event) == event[2]

IsOtherEntry(entry) ==
    IF Len(entry) = 1
    THEN entry[1] \in Nat
    ELSE FALSE

IsTxEntry(entry) ==
    IF Len(entry) = 2
    THEN /\ entry[1] \in Nat
         /\ entry[2] \in Nat
    ELSE FALSE

LedgerEntryOK(entry) == IsOtherEntry(entry) \/ IsTxEntry(entry)
EntryView(entry) == entry[1]
EntryTransaction(entry) == entry[2]

Prefix(seq, n) ==
    IF n = 0 THEN <<>> ELSE SubSeq(seq, 1, n)

PrefixBefore(seq, n) == Prefix(seq, n - 1)

RECURSIVE ApplicationHistory(_)
ApplicationHistory(ledger) ==
    IF Len(ledger) = 0 THEN <<>>
    ELSE LET prior == Prefix(ledger, Len(ledger) - 1) IN
         IF IsTxEntry(ledger[Len(ledger)])
         THEN Append(ApplicationHistory(prior), EntryTransaction(ledger[Len(ledger)]))
         ELSE ApplicationHistory(prior)

RequestPositions == {i \in 1..Len(V1) : IsRwRequest(V1[i])}
ResponsePositions == {i \in 1..Len(V1) : IsRwResponse(V1[i])}
StatusPositions == {i \in 1..Len(V1) : IsStatusResponse(V1[i])}
CommittedStatusPositions ==
    {i \in StatusPositions : IsCommittedStatus(V1[i])}
InvalidStatusPositions ==
    {i \in StatusPositions : IsInvalidStatus(V1[i])}

RequestedTransactions == {RequestTransaction(V1[i]) : i \in RequestPositions}
RespondedTransactions == {ResponseTransaction(V1[i]) : i \in ResponsePositions}

CommittedIds == {StatusId(V1[i]) : i \in CommittedStatusPositions}
InvalidIds == {StatusId(V1[i]) : i \in InvalidStatusPositions}

TransactionPositions(ledger, tx) ==
    {i \in 1..Len(ledger) : IsTxEntry(ledger[i]) /\ EntryTransaction(ledger[i]) = tx}

ExecutedTransactions ==
    {tx \in RequestedTransactions :
        \E branch \in 1..Len(V2) : TransactionPositions(V2[branch], tx) # {}}

UnexecutedTransactions == RequestedTransactions \ ExecutedTransactions
UnrespondedTransactions == RequestedTransactions \ RespondedTransactions

ResponseForId(txid) ==
    CHOOSE event \in {V1[i] : i \in ResponsePositions} : ResponseId(event) = txid

TransactionForId(txid) == ResponseTransaction(ResponseForId(txid))

HighestLedger == V2[Len(V2)]

EntryForResponse(event) ==
    TxEntry(ResponseId(event)[1], ResponseTransaction(event))

LedgerContainsResponse(ledger, event) ==
    /\ Len(ledger) >= ResponseId(event)[2]
    /\ ledger[ResponseId(event)[2]] = EntryForResponse(event)

HighestLedgerContainsResponse(event) == LedgerContainsResponse(HighestLedger, event)

LedgerContainsCommittedEntries(ledger) ==
    \A txid \in CommittedIds :
        /\ Len(ledger) >= txid[2]
        /\ ledger[txid[2]] = TxEntry(txid[1], TransactionForId(txid))

CommittedPrefixLengthOK(length) ==
    \A txid \in CommittedIds : txid[2] <= length

LedgerLengthsBounded(ledgers) ==
    \A branch \in 1..Len(ledgers) : Len(ledgers[branch]) <= HistoryLimit

HistoryBounded(history) == Len(history) <= HistoryLimit

Init ==
    /\ V1 = <<>>
    /\ V2 = [branch \in 1..FirstBranch |-> <<>>]

RwTxRequestAction ==
    /\ V1' = Append(V1, RwRequest(Len(V1) + 1))
    /\ UNCHANGED V2

RwTxExecuteAction ==
    \E tx \in UnexecutedTransactions :
      \E branch \in 1..Len(V2) :
        /\ V2' = [V2 EXCEPT ![branch] = Append(@, TxEntry(branch, tx))]
        /\ UNCHANGED V1

RwTxResponseAction ==
    \E branch \in 1..Len(V2) :
      \E position \in 1..Len(V2[branch]) :
        LET entry == V2[branch][position] IN
        /\ IsTxEntry(entry)
        /\ EntryTransaction(entry) \in UnrespondedTransactions
        /\ V1' = Append(V1,
                         RwResponse(EntryTransaction(entry),
                                    ApplicationHistory(PrefixBefore(V2[branch], position)),
                                    <<EntryView(entry), position>>))
        /\ UNCHANGED V2

StatusCommittedResponseAction ==
    \E position \in ResponsePositions :
      LET response == V1[position] IN
        /\ HighestLedgerContainsResponse(response)
        /\ ResponseId(response) \notin InvalidIds
        /\ V1' = Append(V1, StatusResponse(ResponseId(response), CommittedStatus))
        /\ UNCHANGED V2

AppendOtherTxnAction ==
    /\ Len(V2) > 0
    /\ V2' = [V2 EXCEPT ![Len(V2)] = Append(@, OtherEntry(Len(V2)))]
    /\ UNCHANGED V1

TruncateLedgerAction ==
    \E branch \in 1..Len(V2) :
      \E length \in 0..Len(V2[branch]) :
        /\ LedgerContainsCommittedEntries(V2[branch])
        /\ CommittedPrefixLengthOK(length)
        /\ V2' = Append(V2, Prefix(V2[branch], length))
        /\ UNCHANGED V1

OverwrittenAtSequence(response) ==
    /\ Len(V2) > ResponseId(response)[1]
    /\ Len(HighestLedger) >= ResponseId(response)[2]
    /\ HighestLedger[ResponseId(response)[2]] # EntryForResponse(response)

FuturePositionRuledOut(response) ==
    /\ Len(V2) > ResponseId(response)[1]
    /\ Len(HighestLedger) < ResponseId(response)[2]

BypassedByCommittedView(response) ==
    /\ \E txid \in CommittedIds : txid[1] > ResponseId(response)[1]
    /\ Len(HighestLedger) >= ResponseId(response)[2]
    /\ HighestLedger[ResponseId(response)[2]] # EntryForResponse(response)

InvalidResponse(response) ==
    OverwrittenAtSequence(response)
    \/ BypassedByCommittedView(response)
    \/ FuturePositionRuledOut(response)

StatusInvalidResponseAction ==
    \E position \in ResponsePositions :
      LET response == V1[position] IN
        /\ ResponseId(response) \notin CommittedIds
        /\ InvalidResponse(response)
        /\ V1' = Append(V1, StatusResponse(ResponseId(response), InvalidStatus))
        /\ UNCHANGED V2

MCTruncateLedgerAction ==
    /\ TruncateLedgerAction
    /\ Len(V2') <= ViewLimit
    /\ LedgerLengthsBounded(V2')

MCStatusInvalidResponseAction ==
    /\ StatusInvalidResponseAction
    /\ HistoryBounded(V1')

MCNextMultiNodeAction ==
    \/ /\ RwTxRequestAction
       /\ HistoryBounded(V1')
    \/ /\ RwTxExecuteAction
       /\ LedgerLengthsBounded(V2')
    \/ /\ RwTxResponseAction
       /\ HistoryBounded(V1')
    \/ /\ StatusCommittedResponseAction
       /\ HistoryBounded(V1')
    \/ /\ AppendOtherTxnAction
       /\ LedgerLengthsBounded(V2')
    \/ MCTruncateLedgerAction
    \/ MCStatusInvalidResponseAction

Next == MCNextMultiNodeAction

LedgerTypeOK ==
    /\ V2 \in Seq(Seq(Seq(Nat)))
    /\ \A branch \in 1..Len(V2) :
          \A position \in 1..Len(V2[branch]) :
              /\ LedgerEntryOK(V2[branch][position])
              /\ EntryView(V2[branch][position]) \in 1..branch
              /\ position = 1 \/
                 EntryView(V2[branch][position - 1]) <= EntryView(V2[branch][position])

TypeOK ==
    /\ \A position \in 1..Len(V1) : EventOK(V1[position])
    /\ LedgerTypeOK
    /\ FirstBranch \in Nat
    /\ HistoryLimit \in Nat
    /\ ViewLimit \in Nat

LedgersMonoProp ==
    \A branch \in 1..Len(V2) :
      \A position \in 2..Len(V2[branch]) :
          EntryView(V2[branch][position - 1]) <= EntryView(V2[branch][position]
          )

CommittedNeverInvalid == CommittedIds \cap InvalidIds = {}
InvalidNeverCommitted == InvalidIds \cap CommittedIds = {}

PrefixOf(left, right) ==
    /\ Len(left) <= Len(right)
    /\ \A index \in 1..Len(left) : left[index] = right[index]

CommittedObservationsCompatible ==
    \A first \in {V1[i] : i \in ResponsePositions} :
      \A second \in {V1[i] : i \in ResponsePositions} :
        /\ ResponseId(first) \in CommittedIds
        /\ ResponseId(second) \in CommittedIds
        => PrefixOf(ResponseObserved(first), ResponseObserved(second))
           \/ PrefixOf(ResponseObserved(second), ResponseObserved(first))

CommittedEntriesRetained == LedgerContainsCommittedEntries(HighestLedger)

ExternalHistorySafety ==
    /\ CommittedNeverInvalid
    /\ InvalidNeverCommitted
    /\ CommittedObservationsCompatible
    /\ CommittedEntriesRetained

O2 == TRUE

MCSpecMultiNode ==
    Init /\ [][MCNextMultiNodeAction]_vars /\ O2

O1 == MCNextMultiNodeAction
O3 == TypeOK /\ LedgersMonoProp
O4 == ExternalHistorySafety

=============================================================================
