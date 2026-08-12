------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS RwTxRequest, RwTxResponse, RoTxRequest, RoTxResponse,
          TxStatusReceived, CommittedStatus, InvalidStatus,
          FirstBranch, HistoryLimit

VARIABLES V1, V2

vars == <<V1, V2>>

\* V1 is the client-visible history. V2 is the only ledger branch.
\* A record uses the same fields for every history event.
NoTxId == [view |-> FirstBranch, seq |-> 0]
NoStatus == [none |-> TRUE]
NoObservedLedger == <<>>

TxId(seq) == [view |-> FirstBranch, seq |-> seq]

LedgerEntry(tx, seq) == [tx |-> tx, txid |-> TxId(seq)]

RequestEvent(tx) ==
    [kind     |-> RwTxRequest,
     tx       |-> tx,
     txid     |-> NoTxId,
     observed |-> NoObservedLedger,
     status   |-> NoStatus]

ResponseEvent(tx, txid, observed) ==
    [kind     |-> RwTxResponse,
     tx       |-> tx,
     txid     |-> txid,
     observed |-> observed,
     status   |-> NoStatus]

CommittedEvent(tx, txid) ==
    [kind     |-> TxStatusReceived,
     tx       |-> tx,
     txid     |-> txid,
     observed |-> NoObservedLedger,
     status   |-> CommittedStatus]

TxIdType == [view : {FirstBranch}, seq : Nat]
LedgerEntryType == [tx : Nat, txid : TxIdType]
HistoryEventType ==
    [kind     : {RwTxRequest, RwTxResponse, TxStatusReceived},
     tx       : Nat,
     txid     : TxIdType,
     observed : Seq(LedgerEntryType),
     status   : {NoStatus, CommittedStatus, InvalidStatus}]

HistoryEvents(history) ==
    {history[i] : i \in 1..Len(history)}

EventsOfKind(history, kind) ==
    {event \in HistoryEvents(history) : event.kind = kind}

RequestEvents(history) == EventsOfKind(history, RwTxRequest)
ResponseEvents(history) == EventsOfKind(history, RwTxResponse)
StatusEvents(history) == EventsOfKind(history, TxStatusReceived)

RequestedTxs(history) == {event.tx : event \in RequestEvents(history)}
ObservedTxs(history) == {event.tx : event \in ResponseEvents(history)}
StatusTxs(history) == {event.tx : event \in StatusEvents(history)}

CommittedEvents(history) ==
    {event \in StatusEvents(history) : event.status = CommittedStatus}

InvalidEvents(history) ==
    {event \in StatusEvents(history) : event.status = InvalidStatus}

CommittedTxs(history) == {event.tx : event \in CommittedEvents(history)}
InvalidTxs(history) == {event.tx : event \in InvalidEvents(history)}

LedgerEntries(ledger) ==
    {ledger[i] : i \in 1..Len(ledger)}

LedgerTxs(ledger) == {entry.tx : entry \in LedgerEntries(ledger)}
LedgerTxIds(ledger) == {entry.txid : entry \in LedgerEntries(ledger)}
LedgerSeqNums(ledger) == {entry.txid.seq : entry \in LedgerEntries(ledger)}

EntryForTx(ledger, tx) ==
    CHOOSE entry \in LedgerEntries(ledger) : entry.tx = tx

LedgerPrefix(ledger, length) ==
    [index \in 1..length |-> ledger[index]]

IsPrefix(prefix, sequence) ==
    /\ Len(prefix) <= Len(sequence)
    /\ \A index \in 1..Len(prefix) : prefix[index] = sequence[index]

RequestCount(history) ==
    Cardinality({index \in 1..Len(history) : history[index].kind = RwTxRequest})

NextRequestNumber(history) == RequestCount(history) + 1

EarlierRequest(history, position, tx) ==
    \E index \in 1..(position - 1) :
        /\ history[index].kind = RwTxRequest
        /\ history[index].tx = tx

EarlierResponse(history, position, tx, txid) ==
    \E index \in 1..(position - 1) :
        /\ history[index].kind = RwTxResponse
        /\ history[index].tx = tx
        /\ history[index].txid = txid

LedgerHasEntry(ledger, tx, txid) ==
    /\ txid.seq \in 1..Len(ledger)
    /\ ledger[txid.seq] = [tx |-> tx, txid |-> txid]

Init ==
    /\ V1 = <<>>
    /\ V2 = <<>>

\* O2 accepts one new read-write request while the visible history has room.
MCRwTxRequestAction ==
    /\ Len(V1) < HistoryLimit
    /\ V1' = Append(V1, RequestEvent(NextRequestNumber(V1)))
    /\ UNCHANGED V2

\* O1 executes one requested transaction only once on the branch.
RwTxExecuteAction ==
    \E tx \in RequestedTxs(V1) \ LedgerTxs(V2) :
        /\ V2' = Append(V2, LedgerEntry(tx, Len(V2) + 1))
        /\ UNCHANGED V1

\* O3 returns one response for an executed transaction.
MCRwTxResponseAction ==
    /\ Len(V1) < HistoryLimit
    /\ \E tx \in LedgerTxs(V2) \ ObservedTxs(V1) :
        LET entry == EntryForTx(V2, tx) IN
        /\ V1' = Append(V1,
              ResponseEvent(tx, entry.txid,
                            LedgerPrefix(V2, entry.txid.seq)))
        /\ UNCHANGED V2

\* O4 is disabled. A single-node branch cannot return an invalid status.
MCStatusInvalidResponseAction == FALSE

\* O5 returns a committed status only for the current branch entry.
MCStatusCommittedResponseAction ==
    /\ Len(V1) < HistoryLimit
    /\ \E tx \in ObservedTxs(V1) \ CommittedTxs(V1) :
        LET entry == EntryForTx(V2, tx) IN
        LET response == CHOOSE event \in ResponseEvents(V1) : event.tx = tx IN
        /\ LedgerHasEntry(V2, tx, response.txid)
        /\ response.txid = entry.txid
        /\ V1' = Append(V1, CommittedEvent(tx, response.txid))
        /\ UNCHANGED V2

O1 == RwTxExecuteAction
O2 == MCRwTxRequestAction
O3 == MCRwTxResponseAction
O4 == MCStatusInvalidResponseAction
O5 == MCStatusCommittedResponseAction

MCNextSingleNodeAction == O1 \/ O2 \/ O3 \/ O4 \/ O5

MCSpecSingleNode == Init /\ [][MCNextSingleNodeAction]_vars

LedgerTypeOK ==
    /\ V2 \in Seq(LedgerEntryType)
    /\ \A index \in 1..Len(V2) :
        /\ V2[index].txid = TxId(index)
        /\ V2[index].tx \in RequestedTxs(V1)

TypeOK ==
    /\ HistoryLimit \in Nat
    /\ V1 \in Seq(HistoryEventType)
    /\ Len(V1) <= HistoryLimit
    /\ LedgerTypeOK
    /\ Len(V2) <= RequestCount(V1)

\* Every stored response prefix remains a prefix of the append-only branch.
LedgersMonoProp ==
    \A response \in ResponseEvents(V1) : IsPrefix(response.observed, V2)

\* A response or a status follows the request that it handles.
AllReceivedIsFirstSentInv ==
    \A position \in 1..Len(V1) :
        LET event == V1[position] IN
        event.kind \in {RwTxResponse, TxStatusReceived} =>
            EarlierRequest(V1, position, event.tx)

\* A committed status follows the matching observed response.
AllCommittedObservedInv ==
    \A position \in 1..Len(V1) :
        LET event == V1[position] IN
        /\ event.kind = TxStatusReceived
        /\ event.status = CommittedStatus
        => EarlierResponse(V1, position, event.tx, event.txid)

\* Every response names a sent request and its branch entry.
OnlyObserveSentRequestsInv ==
    \A response \in ResponseEvents(V1) :
        /\ response.tx \in RequestedTxs(V1)
        /\ LedgerHasEntry(V2, response.tx, response.txid)
        /\ response.txid.seq \in 1..Len(response.observed)
        /\ response.observed[response.txid.seq] =
              [tx |-> response.tx, txid |-> response.txid]

\* Request numbers and branch transaction numbers are unique.
UniqueTxsInv ==
    /\ Cardinality(RequestedTxs(V1)) = RequestCount(V1)
    /\ Cardinality(LedgerTxs(V2)) = Len(V2)

\* A branch uses each view-tagged transaction identifier only once.
UniqueTxIdsInv == Cardinality(LedgerTxIds(V2)) = Len(V2)

\* A branch uses its sequence numbers once and without gaps.
UniqueSeqNumsInv ==
    /\ Cardinality(LedgerSeqNums(V2)) = Len(V2)
    /\ LedgerSeqNums(V2) = 1..Len(V2)

\* Each terminal status is unique and has a terminal value.
CommittedOrInvalidStrongInv ==
    /\ \A status \in StatusEvents(V1) :
        status.status \in {CommittedStatus, InvalidStatus}
    /\ \A tx \in StatusTxs(V1) :
        Cardinality({status \in StatusEvents(V1) : status.tx = tx}) = 1

\* A read-write response observes one prefix that contains its transaction.
RwSerializableInv ==
    \A response \in ResponseEvents(V1) :
        /\ IsPrefix(response.observed, V2)
        /\ response.txid.seq \in 1..Len(response.observed)
        /\ response.observed[response.txid.seq] =
              [tx |-> response.tx, txid |-> response.txid]

\* A committed transaction remains in its observed serial branch prefix.
CommittedRwSerializableInv ==
    \A committed \in CommittedEvents(V1) :
        \E response \in ResponseEvents(V1) :
            /\ response.tx = committed.tx
            /\ response.txid = committed.txid
            /\ IsPrefix(response.observed, V2)
            /\ committed.txid.seq \in 1..Len(response.observed)
            /\ response.observed[committed.txid.seq] =
                  [tx |-> committed.tx, txid |-> committed.txid]

\* An invalid status cannot be observed as a read-write response.
InvalidNotObservedInv == InvalidTxs(V1) \cap ObservedTxs(V1) = {}

\* An invalid status cannot also be committed.
InvalidNotObservedByCommittedInv == InvalidTxs(V1) \cap CommittedTxs(V1) = {}

\* The service sends at most one read-write response for each transaction.
AtMostOnceObservedInv ==
    \A tx \in ObservedTxs(V1) :
        Cardinality({response \in ResponseEvents(V1) : response.tx = tx}) <= 1

\* This predicate becomes true on a trace that reaches a committed status.
SomeCommittedTxDebugInv == CommittedTxs(V1) # {}

=============================================================================
