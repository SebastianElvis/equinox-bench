------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, Sequences, FiniteSets

(*******************************************************************************
This module models one CCF node.  The node has one branch and one view.
V1 is the client-visible history.  V2 is the current ledger on that branch.
*******************************************************************************)

CONSTANTS RwTxRequest, RwTxResponse, RoTxRequest, RoTxResponse,
          TxStatusReceived, CommittedStatus, InvalidStatus,
          FirstBranch, HistoryLimit

VARIABLES V1, V2

vars == <<V1, V2>>

(*******************************************************************************
Record constructors.
*******************************************************************************)

TxId(seqNo) == [view |-> FirstBranch, seq |-> seqNo]

LedgerEntry(tx, seqNo) ==
    [tx |-> tx, txId |-> TxId(seqNo)]

RequestEvent(tx) ==
    [kind |-> RwTxRequest, tx |-> tx]

ResponseEvent(tx, id, observed) ==
    [kind |-> RwTxResponse, tx |-> tx, txId |-> id,
     observed |-> observed]

StatusEvent(tx, id, status) ==
    [kind |-> TxStatusReceived, tx |-> tx, txId |-> id,
     status |-> status]

TxIdSet == {TxId(seqNo) : seqNo \in Nat}

LedgerEntrySet ==
    {LedgerEntry(tx, seqNo) : tx \in Nat, seqNo \in Nat}

RequestEventSet == {RequestEvent(tx) : tx \in Nat}

ResponseEventSet ==
    {ResponseEvent(tx, id, observed) :
        tx \in Nat, id \in TxIdSet, observed \in Seq(LedgerEntrySet)}

StatusEventSet ==
    {StatusEvent(tx, id, status) :
        tx \in Nat, id \in TxIdSet,
        status \in {CommittedStatus, InvalidStatus}}

HistoryEventSet ==
    RequestEventSet \cup ResponseEventSet \cup StatusEventSet

(*******************************************************************************
History and ledger selectors.
*******************************************************************************)

Requests ==
    {V1[i] : i \in 1..Len(V1) /\ V1[i].kind = RwTxRequest}

Responses ==
    {V1[i] : i \in 1..Len(V1) /\ V1[i].kind = RwTxResponse}

StatusReplies ==
    {V1[i] : i \in 1..Len(V1) /\ V1[i].kind = TxStatusReceived}

RequestIndexes ==
    {i \in 1..Len(V1) : V1[i].kind = RwTxRequest}

ResponseIndexes ==
    {i \in 1..Len(V1) : V1[i].kind = RwTxResponse}

StatusReplyIndexes ==
    {i \in 1..Len(V1) : V1[i].kind = TxStatusReceived}

RequestedTxs == {request.tx : request \in Requests}

ObservedTxs == {response.tx : response \in Responses}

CommittedTxs ==
    {reply.tx : reply \in StatusReplies /\ reply.status = CommittedStatus}

LedgerTxs == {entry.tx : entry \in V2}

LedgerTxIds == {entry.txId : entry \in V2}

LedgerSeqNums == {entry.txId.seq : entry \in V2}

Prefix(ledger, n) == [i \in 1..n |-> ledger[i]]

EntryForTx(tx) ==
    CHOOSE entry \in V2 : entry.tx = tx

ResponseForTx(tx) ==
    CHOOSE response \in Responses : response.tx = tx

FreshTx == Cardinality(RequestIndexes) + 1

(*******************************************************************************
State predicates.
*******************************************************************************)

LedgerTypeOK ==
    /\ V2 \in Seq(LedgerEntrySet)
    /\ \A seqNo \in 1..Len(V2) :
          /\ V2[seqNo].txId = TxId(seqNo)
          /\ V2[seqNo].tx \in Nat

TypeOK ==
    /\ V1 \in Seq(HistoryEventSet)
    /\ Len(V1) <= HistoryLimit
    /\ LedgerTypeOK
    /\ Len(V2) <= HistoryLimit

(*******************************************************************************
LedgerPrefix says that newLedger keeps every old ledger entry.  The temporal
property below exposes the append-only rule for the single branch.
*******************************************************************************)

LedgerPrefix(oldLedger, newLedger) ==
    /\ Len(oldLedger) <= Len(newLedger)
    /\ \A seqNo \in 1..Len(oldLedger) :
          oldLedger[seqNo] = newLedger[seqNo]

LedgersMonoProp == []LedgerPrefix(V2, V2')

(*******************************************************************************
Initial state and protocol actions.
*******************************************************************************)

Init ==
    /\ V1 = <<>>
    /\ V2 = <<>>

MCRwTxRequestAction ==
    /\ Len(V1) < HistoryLimit
    /\ V1' = Append(V1, RequestEvent(FreshTx))
    /\ UNCHANGED V2

RwTxExecuteAction ==
    \E tx \in RequestedTxs \ LedgerTxs :
        /\ V2' = Append(V2, LedgerEntry(tx, Len(V2) + 1))
        /\ UNCHANGED V1

MCRwTxResponseAction ==
    \E tx \in LedgerTxs \ ObservedTxs :
        /\ tx \in RequestedTxs
        /\ Len(V1) < HistoryLimit
        /\ LET entry == EntryForTx(tx) IN
           V1' = Append(V1,
                    ResponseEvent(tx, entry.txId,
                                  Prefix(V2, entry.txId.seq)))
        /\ UNCHANGED V2

MCStatusCommittedResponseAction ==
    \E tx \in ObservedTxs \ CommittedTxs :
        /\ Len(V1) < HistoryLimit
        /\ LET response == ResponseForTx(tx) IN
           /\ response.txId.view = FirstBranch
           /\ response.txId.seq \in 1..Len(V2)
           /\ V2[response.txId.seq] =
                 LedgerEntry(tx, response.txId.seq)
           /\ V1' = Append(V1,
                    StatusEvent(tx, response.txId, CommittedStatus))
        /\ UNCHANGED V2

(*******************************************************************************
The O1--O5 names keep the protocol interface explicit.  O4 has no fairness.
*******************************************************************************)

O1 == Init
O2 == MCRwTxRequestAction
O3 == MCRwTxResponseAction
O4 == RwTxExecuteAction
O5 == MCStatusCommittedResponseAction

MCNextSingleNodeAction ==
    \/ MCRwTxRequestAction
    \/ RwTxExecuteAction
    \/ MCRwTxResponseAction
    \/ MCStatusCommittedResponseAction

MCSpecSingleNode ==
    Init /\ [][MCNextSingleNodeAction]_vars

(*******************************************************************************
Safety predicates.
*******************************************************************************)

AllReceivedIsFirstSentInv ==
    \A responseIndex \in ResponseIndexes :
        \E requestIndex \in RequestIndexes :
            /\ requestIndex < responseIndex
            /\ V1[requestIndex].tx = V1[responseIndex].tx
            /\ \A otherRequestIndex \in RequestIndexes :
                  V1[otherRequestIndex].tx = V1[requestIndex].tx =>
                  otherRequestIndex = requestIndex

AllCommittedObservedInv ==
    \A replyIndex \in StatusReplyIndexes :
        V1[replyIndex].status = CommittedStatus =>
        \E responseIndex \in ResponseIndexes :
            /\ responseIndex < replyIndex
            /\ V1[responseIndex].tx = V1[replyIndex].tx
            /\ V1[responseIndex].txId = V1[replyIndex].txId

OnlyObserveSentRequestsInv ==
    \A response \in Responses :
        /\ response.tx \in RequestedTxs
        /\ response.tx \in LedgerTxs

UniqueTxsInv ==
    /\ \A requestOneIndex \in RequestIndexes :
       \A requestTwoIndex \in RequestIndexes :
           V1[requestOneIndex].tx = V1[requestTwoIndex].tx =>
           requestOneIndex = requestTwoIndex
    /\ \A entryOneIndex \in 1..Len(V2) :
       \A entryTwoIndex \in 1..Len(V2) :
           V2[entryOneIndex].tx = V2[entryTwoIndex].tx =>
           entryOneIndex = entryTwoIndex

UniqueTxIdsInv ==
    /\ \A entryOneIndex \in 1..Len(V2) :
       \A entryTwoIndex \in 1..Len(V2) :
           V2[entryOneIndex].txId = V2[entryTwoIndex].txId =>
           entryOneIndex = entryTwoIndex
    /\ \A responseOneIndex \in ResponseIndexes :
       \A responseTwoIndex \in ResponseIndexes :
           V1[responseOneIndex].txId = V1[responseTwoIndex].txId =>
           responseOneIndex = responseTwoIndex

UniqueSeqNumsInv ==
    \A entryOneIndex \in 1..Len(V2) :
    \A entryTwoIndex \in 1..Len(V2) :
        V2[entryOneIndex].txId.seq = V2[entryTwoIndex].txId.seq =>
        entryOneIndex = entryTwoIndex

CommittedOrInvalidStrongInv ==
    \A reply \in StatusReplies :
        /\ reply.status \in {CommittedStatus, InvalidStatus}
        /\ reply.status = CommittedStatus

RwSerializableInv ==
    \A response \in Responses :
        /\ response.txId.view = FirstBranch
        /\ response.txId.seq \in 1..Len(V2)
        /\ V2[response.txId.seq] =
              LedgerEntry(response.tx, response.txId.seq)
        /\ response.observed = Prefix(V2, response.txId.seq)

CommittedRwSerializableInv ==
    \A reply \in StatusReplies :
        reply.status = CommittedStatus =>
        /\ reply.txId.view = FirstBranch
        /\ reply.txId.seq \in 1..Len(V2)
        /\ V2[reply.txId.seq] = LedgerEntry(reply.tx, reply.txId.seq)
        /\ \E response \in Responses :
              /\ response.tx = reply.tx
              /\ response.txId = reply.txId
              /\ response.observed = Prefix(V2, reply.txId.seq)

InvalidNotObservedInv ==
    \A response \in Responses :
        \A reply \in StatusReplies :
            reply.tx = response.tx => reply.status # InvalidStatus

InvalidNotObservedByCommittedInv ==
    \A reply \in StatusReplies :
        reply.status = CommittedStatus =>
        \A otherReply \in StatusReplies :
            otherReply.tx = reply.tx => otherReply.status # InvalidStatus

AtMostOnceObservedInv ==
    \A responseOneIndex \in ResponseIndexes :
    \A responseTwoIndex \in ResponseIndexes :
        V1[responseOneIndex].tx = V1[responseTwoIndex].tx =>
        responseOneIndex = responseTwoIndex

SomeCommittedTxDebugInv ==
    \E reply \in StatusReplies : reply.status = CommittedStatus

=============================================================================
