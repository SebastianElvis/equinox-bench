---------------------------- MODULE Solution ----------------------------
(* Bounded single-node Microsoft CCF service, no view changes.               *)
(* V1 is the external client-observable history (requests, responses and    *)
(* commit-status replies).  V2 is the single-node ledger: a function from   *)
(* branch identifiers to the sequence of transaction numbers appended to    *)
(* that branch.  Since there are no view changes, only FirstBranch ever     *)
(* exists and it plays the role of both the (only) branch id and the        *)
(* (only) view number used to tag transaction ids.                          *)

EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS
    RwTxRequest, RwTxResponse,
    RoTxRequest, RoTxResponse,
    TxStatusReceived,
    CommittedStatus, InvalidStatus,
    FirstBranch,
    HistoryLimit

VARIABLES V1, V2

vars == <<V1, V2>>

----------------------------------------------------------------------------
(* Bounds and sentinels *)

TxRange == 1..HistoryLimit
SeqRange == 0..HistoryLimit
ViewRange == {0, FirstBranch}
NoStatus == "NoStatus"
StatusRange == {NoStatus, CommittedStatus, InvalidStatus}
EntryType == {RwTxRequest, RwTxResponse, RoTxRequest, RoTxResponse, TxStatusReceived}

Range(seq) == {seq[i] : i \in DOMAIN seq}

IsPrefix(s, t) == Len(s) <= Len(t) /\ s = SubSeq(t, 1, Len(s))

Entry ==
    [type: EntryType, tx: TxRange, view: ViewRange, seq: SeqRange,
     status: StatusRange, observed: Seq(TxRange)]

RwRequests == {i \in DOMAIN V1 : V1[i].type = RwTxRequest}
RwResponses == {i \in DOMAIN V1 : V1[i].type = RwTxResponse}
StatusReplies == {i \in DOMAIN V1 : V1[i].type = TxStatusReceived}

SentTxs == {V1[i].tx : i \in RwRequests}
NextTxNum == Cardinality(SentTxs) + 1

----------------------------------------------------------------------------
(* Initial state *)

Init ==
    /\ V1 = <<>>
    /\ V2 = [b \in {FirstBranch} |-> <<>>]

----------------------------------------------------------------------------
(* Typing and monotonicity *)

TypeOK ==
    /\ V1 \in Seq(Entry)
    /\ Len(V1) <= HistoryLimit

LedgerTypeOK ==
    V2 \in [{FirstBranch} -> Seq(TxRange)]

LedgersMonoProp ==
    [][ \A b \in DOMAIN V2 : IsPrefix(V2[b], V2'[b]) ]_vars

----------------------------------------------------------------------------
(* Actions *)

(* O2: submit a fresh read-write request while below the history bound. *)
MCRwTxRequestAction ==
    /\ Len(V1) < HistoryLimit
    /\ V1' = Append(V1, [type |-> RwTxRequest, tx |-> NextTxNum, view |-> 0,
                          seq |-> 0, status |-> NoStatus, observed |-> <<>>])
    /\ UNCHANGED V2

(* Appends a requested, not-yet-executed transaction to the ledger. *)
RwTxExecuteAction ==
    /\ \E i \in RwRequests :
        /\ V1[i].tx \notin Range(V2[FirstBranch])
        /\ V2' = [V2 EXCEPT ![FirstBranch] = Append(V2[FirstBranch], V1[i].tx)]
    /\ UNCHANGED V1

(* O3: return one response for an already-executed request. *)
MCRwTxResponseAction ==
    /\ Len(V1) < HistoryLimit
    /\ \E i \in RwRequests :
        /\ V1[i].tx \in Range(V2[FirstBranch])
        /\ ~ \E k \in RwResponses : V1[k].tx = V1[i].tx
        /\ LET t == V1[i].tx
               pos == CHOOSE p \in DOMAIN V2[FirstBranch] : V2[FirstBranch][p] = t
           IN V1' = Append(V1, [type |-> RwTxResponse, tx |-> t, view |-> FirstBranch,
                                 seq |-> pos, status |-> NoStatus,
                                 observed |-> V2[FirstBranch]])
    /\ UNCHANGED V2

(* O5: report commit only when the ledger still holds the same *)
(* view-tagged entry at that sequence number, within the history bound. *)
MCStatusCommittedResponseAction ==
    /\ Len(V1) < HistoryLimit
    /\ \E i \in RwResponses :
        /\ V1[i].seq \in DOMAIN V2[FirstBranch]
        /\ V2[FirstBranch][V1[i].seq] = V1[i].tx
        /\ V1[i].view = FirstBranch
        /\ ~ \E k \in StatusReplies : V1[k].tx = V1[i].tx
        /\ V1' = Append(V1, [type |-> TxStatusReceived, tx |-> V1[i].tx,
                              view |-> V1[i].view, seq |-> V1[i].seq,
                              status |-> CommittedStatus, observed |-> <<>>])
    /\ UNCHANGED V2

MCNextSingleNodeAction ==
    \/ MCRwTxRequestAction
    \/ RwTxExecuteAction
    \/ MCRwTxResponseAction
    \/ MCStatusCommittedResponseAction

(* O4 (RwTxExecuteAction) receives no fairness requirement. *)
MCSpecSingleNode ==
    /\ Init
    /\ [][MCNextSingleNodeAction]_vars
    /\ WF_vars(MCRwTxRequestAction)
    /\ WF_vars(MCRwTxResponseAction)
    /\ WF_vars(MCStatusCommittedResponseAction)

----------------------------------------------------------------------------
(* Invariants *)

AllReceivedIsFirstSentInv ==
    \A i \in RwResponses :
        \A x \in Range(V1[i].observed) :
            \E j \in RwRequests : j < i /\ V1[j].tx = x

AllCommittedObservedInv ==
    \A i \in StatusReplies :
        V1[i].status = CommittedStatus =>
            \E j \in RwResponses : V1[j].tx = V1[i].tx

OnlyObserveSentRequestsInv ==
    \A i \in RwResponses :
        Range(V1[i].observed) \subseteq {V1[j].tx : j \in RwRequests}

UniqueTxsInv ==
    \A p, q \in DOMAIN V2[FirstBranch] :
        p # q => V2[FirstBranch][p] # V2[FirstBranch][q]

UniqueTxIdsInv ==
    \A i, j \in RwResponses :
        (V1[i].view = V1[j].view /\ V1[i].seq = V1[j].seq) => V1[i].tx = V1[j].tx

UniqueSeqNumsInv ==
    \A i, j \in RwResponses :
        (i # j /\ V1[i].tx # V1[j].tx) => V1[i].seq # V1[j].seq

CommittedOrInvalidStrongInv ==
    \A i \in StatusReplies :
        \/ V1[i].status = InvalidStatus
        \/ /\ V1[i].status = CommittedStatus
           /\ V1[i].seq \in DOMAIN V2[FirstBranch]
           /\ V2[FirstBranch][V1[i].seq] = V1[i].tx

RwSerializableInv ==
    \A i, j \in RwResponses :
        \/ IsPrefix(V1[i].observed, V1[j].observed)
        \/ IsPrefix(V1[j].observed, V1[i].observed)

CommittedRwSerializableInv ==
    \A i, j \in StatusReplies :
        (V1[i].status = CommittedStatus /\ V1[j].status = CommittedStatus
            /\ V1[i].tx # V1[j].tx) => V1[i].seq # V1[j].seq

InvalidNotObservedInv ==
    \A i \in RwResponses :
        \A x \in Range(V1[i].observed) :
            ~ \E k \in StatusReplies : V1[k].tx = x /\ V1[k].status = InvalidStatus

InvalidNotObservedByCommittedInv ==
    \A i \in StatusReplies :
        V1[i].status = CommittedStatus =>
            ~ \E k \in StatusReplies : V1[k].tx = V1[i].tx /\ V1[k].status = InvalidStatus

AtMostOnceObservedInv ==
    \A i, j \in RwResponses : V1[i].tx = V1[j].tx => i = j

SomeCommittedTxDebugInv ==
    ~ \E i \in StatusReplies : V1[i].status = CommittedStatus

=============================================================================
