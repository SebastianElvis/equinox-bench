---------------- MODULE Solution ----------------
EXTENDS Sequences, Naturals, FiniteSets

\* This module models one CCF node.  The node has one branch and one view.

CONSTANTS RwTxRequest, RwTxResponse, RoTxRequest, RoTxResponse,
          TxStatusReceived, CommittedStatus, InvalidStatus,
          FirstBranch, HistoryLimit

VARIABLES V1, V2

vars == <<V1, V2>>

\* A transaction identifier always has the fixed single-node view tag.
TxId(viewValue, sequenceValue) ==
    [view |-> viewValue, seq |-> sequenceValue]

LedgerEntry(tx, sequenceValue) ==
    [tx |-> tx,
     txId |-> TxId(FirstBranch, sequenceValue)]

RwRequestMessage(tx) ==
    [type |-> RwTxRequest,
     tx |-> tx]

RwResponseMessage(tx, id, prefix) ==
    [type |-> RwTxResponse,
     tx |-> tx,
     txId |-> id,
     observed |-> prefix]

CommittedStatusMessage(tx, id) ==
    [type |-> TxStatusReceived,
     tx |-> tx,
     txId |-> id,
     status |-> CommittedStatus]

TxIdType ==
    [view : {FirstBranch}, seq : Nat]

LedgerEntryType ==
    [tx : Nat, txId : TxIdType]

RwRequestMessageType ==
    [type : {RwTxRequest}, tx : Nat]

RwResponseMessageType ==
    [type : {RwTxResponse}, tx : Nat, txId : TxIdType,
     observed : Seq(LedgerEntryType)]

StatusMessageType ==
    [type : {TxStatusReceived}, tx : Nat, txId : TxIdType,
     status : {CommittedStatus, InvalidStatus}]

MessageType ==
    RwRequestMessageType \cup RwResponseMessageType \cup StatusMessageType

\* These sets use history indexes.  A sequence is a function in TLA+.
RequestTxs ==
    {V1[i].tx : i \in DOMAIN V1, V1[i].type = RwTxRequest}

ExecutedTxs ==
    {V2[i].tx : i \in DOMAIN V2}

RespondedTxs ==
    {V1[i].tx : i \in DOMAIN V1, V1[i].type = RwTxResponse}

CommittedTxs ==
    {V1[i].tx : i \in DOMAIN V1,
                 V1[i].type = TxStatusReceived /\
                 V1[i].status = CommittedStatus}

InvalidTxs ==
    {V1[i].tx : i \in DOMAIN V1,
                 V1[i].type = TxStatusReceived /\
                 V1[i].status = InvalidStatus}

\* The request action allocates numbers in order.  This also keeps the
\* finite model independent from an unbounded choice over Nat.
FreshTxNumber == 1 + Cardinality(RequestTxs)

EntryIndex(tx) ==
    CHOOSE i \in DOMAIN V2 : V2[i].tx = tx

EntryFor(tx) == V2[EntryIndex(tx)]

IsPrefix(prefix, ledger) ==
    /\ Len(prefix) <= Len(ledger)
    /\ \A i \in DOMAIN prefix : prefix[i] = ledger[i]

HasMatchingResponse(tx, id) ==
    \E i \in DOMAIN V1 :
        /\ V1[i].type = RwTxResponse
        /\ V1[i].tx = tx
        /\ V1[i].txId = id

Init ==
    /\ HistoryLimit \in Nat
    /\ V1 = <<>>
    /\ V2 = <<>>

\* O2 accepts one new read-write request while the external trace has room.
MCRwTxRequestAction ==
    /\ Len(V1) < HistoryLimit
    /\ V1' = Append(V1, RwRequestMessage(FreshTxNumber))
    /\ UNCHANGED V2

\* The node appends each requested transaction at most once.
RwTxExecuteAction ==
    \E tx \in (RequestTxs \ ExecutedTxs) :
        /\ V2' = Append(V2, LedgerEntry(tx, Len(V2) + 1))
        /\ UNCHANGED V1

\* O3 returns one response for an executed transaction.  The response holds
\* the ledger prefix through that transaction and its view-tagged identifier.
MCRwTxResponseAction ==
    \E tx \in (ExecutedTxs \ RespondedTxs) :
        LET entry == EntryFor(tx) IN
        /\ Len(V1) < HistoryLimit
        /\ V1' = Append(V1,
                         RwResponseMessage(tx, entry.txId,
                                           SubSeq(V2, 1, entry.txId.seq)))
        /\ UNCHANGED V2

\* O5 can report commit only for a returned response.  The entry must still
\* be present at the identifier sequence in the current single ledger.
MCStatusCommittedResponseAction ==
    \E tx \in (RespondedTxs \ (CommittedTxs \cup InvalidTxs)) :
        LET entry == EntryFor(tx) IN
        /\ tx \in ExecutedTxs
        /\ Len(V1) < HistoryLimit
        /\ entry.txId.seq \in DOMAIN V2
        /\ V2[entry.txId.seq] = entry
        /\ HasMatchingResponse(tx, entry.txId)
        /\ V1' = Append(V1, CommittedStatusMessage(tx, entry.txId))
        /\ UNCHANGED V2

\* O1 has no state change in this bounded client model.
O1 == FALSE

O2 == MCRwTxRequestAction

O3 == MCRwTxResponseAction

\* O4 is the local execution action.  MCSpecSingleNode gives it no fairness.
O4 == RwTxExecuteAction

O5 == MCStatusCommittedResponseAction

MCNextSingleNodeAction ==
    \/ O2
    \/ O4
    \/ O3
    \/ O5

MCSpecSingleNode ==
    Init /\ [][MCNextSingleNodeAction]_vars

LedgerTypeOK ==
    /\ V2 \in Seq(LedgerEntryType)
    /\ \A i \in DOMAIN V2 :
        /\ (V2[i].txId).view = FirstBranch
        /\ (V2[i].txId).seq = i
        /\ V2[i].tx \in 1..HistoryLimit

TypeOK ==
    /\ HistoryLimit \in Nat
    /\ V1 \in Seq(MessageType)
    /\ Len(V1) <= HistoryLimit
    /\ LedgerTypeOK

\* Every state change retains the old ledger as a prefix of the new ledger.
LedgersMonoProp ==
    []IsPrefix(V2, V2')

\* Every response and every status reply follows a first request for its tx.
AllReceivedIsFirstSentInv ==
    \A i \in DOMAIN V1 :
        (V1[i].type = RwTxResponse \/
         V1[i].type = TxStatusReceived) =>
            \E j \in 1..(i - 1) :
                /\ V1[j].type = RwTxRequest
                /\ V1[j].tx = V1[i].tx
                /\ \A k \in 1..(j - 1) :
                    ~ (V1[k].type = RwTxRequest /\
                       V1[k].tx = V1[i].tx)

\* A committed status always has an earlier response that observed its entry.
AllCommittedObservedInv ==
    \A i \in DOMAIN V1 :
        (V1[i].type = TxStatusReceived /\
         V1[i].status = CommittedStatus) =>
            \E j \in 1..(i - 1) :
                /\ V1[j].type = RwTxResponse
                /\ V1[j].tx = V1[i].tx
                /\ V1[j].txId = V1[i].txId
                /\ (V1[i].txId).seq \in DOMAIN V1[j].observed
                /\ (V1[j].observed[(V1[i].txId).seq]).tx = V1[i].tx
                /\ (V1[j].observed[(V1[i].txId).seq]).txId = V1[i].txId

\* A response can observe only requests that the service already accepted.
OnlyObserveSentRequestsInv ==
    \A i \in DOMAIN V1 :
        V1[i].type = RwTxResponse =>
            \A k \in DOMAIN V1[i].observed :
                /\ (V1[i].observed[k].txId).view = FirstBranch
                /\ (V1[i].observed[k].txId).seq = k
                /\ \E j \in 1..(i - 1) :
                    /\ V1[j].type = RwTxRequest
                    /\ V1[j].tx = (V1[i].observed[k]).tx

UniqueTxsInv ==
    /\ \A i \in DOMAIN V1 :
        \A j \in DOMAIN V1 :
            (V1[i].type = RwTxRequest /\
             V1[j].type = RwTxRequest /\
             V1[i].tx = V1[j].tx) => i = j
    /\ \A i \in DOMAIN V2 :
        \A j \in DOMAIN V2 :
            V2[i].tx = V2[j].tx => i = j

UniqueTxIdsInv ==
    \A i \in DOMAIN V2 :
        \A j \in DOMAIN V2 :
            i # j => V2[i].txId # V2[j].txId

UniqueSeqNumsInv ==
    \A i \in DOMAIN V2 :
        \A j \in DOMAIN V2 :
            i # j => (V2[i].txId).seq # (V2[j].txId).seq

CommittedOrInvalidStrongInv ==
    \A i \in DOMAIN V1 :
        V1[i].type = TxStatusReceived =>
            V1[i].status = CommittedStatus \/
            V1[i].status = InvalidStatus

\* Each returned read-write result is one serial prefix of the ledger.
RwSerializableInv ==
    \A i \in DOMAIN V1 :
        V1[i].type = RwTxResponse =>
            /\ IsPrefix(V1[i].observed, V2)
            /\ Len(V1[i].observed) = (V1[i].txId).seq
            /\ (V1[i].txId).seq \in DOMAIN V1[i].observed
            /\ (V1[i].observed[(V1[i].txId).seq]).tx = V1[i].tx
            /\ (V1[i].observed[(V1[i].txId).seq]).txId = V1[i].txId

\* A commit refers to an entry in the same serial ledger and to a response.
CommittedRwSerializableInv ==
    \A i \in DOMAIN V1 :
        (V1[i].type = TxStatusReceived /\
         V1[i].status = CommittedStatus) =>
            /\ (V1[i].txId).seq \in DOMAIN V2
            /\ (V2[(V1[i].txId).seq]).tx = V1[i].tx
            /\ (V2[(V1[i].txId).seq]).txId = V1[i].txId
            /\ \E j \in DOMAIN V1 :
                /\ V1[j].type = RwTxResponse
                /\ V1[j].tx = V1[i].tx
                /\ V1[j].txId = V1[i].txId
                /\ IsPrefix(V1[j].observed, V2)

InvalidNotObservedInv ==
    \A i \in DOMAIN V1 :
        V1[i].type = RwTxResponse =>
            \A k \in DOMAIN V1[i].observed :
                \A j \in DOMAIN V1 :
                    (V1[j].type = TxStatusReceived /\
                     V1[j].status = InvalidStatus) =>
                        V1[j].tx # (V1[i].observed[k]).tx

InvalidNotObservedByCommittedInv ==
    \A i \in DOMAIN V1 :
        \A j \in DOMAIN V1 :
            (V1[i].type = TxStatusReceived /\
             V1[i].status = CommittedStatus /\
             V1[j].type = TxStatusReceived /\
             V1[j].status = InvalidStatus) => V1[i].tx # V1[j].tx

AtMostOnceObservedInv ==
    \A i \in DOMAIN V1 :
        \A j \in DOMAIN V1 :
            (V1[i].type = RwTxResponse /\
             V1[j].type = RwTxResponse /\
             V1[i].tx = V1[j].tx) => i = j

\* This debug invariant is true before a commit and false after one.  A TLC
\* violation therefore provides a finite witness that a commit is reachable.
SomeCommittedTxDebugInv ==
    ~ (\E i \in DOMAIN V1 :
          V1[i].type = TxStatusReceived /\
          V1[i].status = CommittedStatus)

=================================================
