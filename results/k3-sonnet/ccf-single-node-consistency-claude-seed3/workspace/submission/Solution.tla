---------------------------- MODULE Solution ----------------------------
(* Bounded single-node Microsoft CCF service, no view changes.
   V1 is the external, ordered client history (requests, responses,
   status replies). V2 is the single-node append-only ledger branch. *)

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

ASSUME HistoryLimit \in Nat \ {0}

----------------------------------------------------------------------------
(* Bounded pool of client transaction numbers / ledger positions used by
   the finite, model-checkable instantiation of the service.  At most
   HistoryLimit external events can ever be recorded, so this pool is
   always large enough to provide a fresh number while under the bound. *)
Nums == 1..HistoryLimit

IsPrefix(s, t) == /\ Len(s) <= Len(t)
                   /\ SubSeq(t, 1, Len(s)) = s

----------------------------------------------------------------------------
(* Typing *)

LedgerEntryType == [view: {FirstBranch}, tx: Nums]

TxIdType == [view: {FirstBranch}, seqnum: Nums]

RequestEventType == [type: {RwTxRequest}, tx: Nums]

ResponseEventType == [type: {RwTxResponse},
                       tx: Nums,
                       observed: Seq(LedgerEntryType),
                       txID: TxIdType]

StatusEventType == [type: {TxStatusReceived},
                     tx: Nums,
                     txID: TxIdType,
                     status: {CommittedStatus, InvalidStatus}]

TypeOK == V1 \in Seq(RequestEventType \cup ResponseEventType \cup StatusEventType)

LedgerTypeOK == V2 \in Seq(LedgerEntryType)

----------------------------------------------------------------------------
(* History bookkeeping helpers *)

RequestIndices  == {i \in 1..Len(V1) : V1[i].type = RwTxRequest}
ResponseIndices == {i \in 1..Len(V1) : V1[i].type = RwTxResponse}
StatusIndices   == {i \in 1..Len(V1) : V1[i].type = TxStatusReceived}

RequestedTxs == {V1[i].tx : i \in RequestIndices}
RespondedTxs == {V1[i].tx : i \in ResponseIndices}
ExecutedTxs  == {V2[i].tx : i \in 1..Len(V2)}

----------------------------------------------------------------------------
(* Initial state: empty history, empty ledger. *)

Init == /\ V1 = <<>>
        /\ V2 = <<>>

O1 == Init

----------------------------------------------------------------------------
(* A client submits a fresh read-write request, while the external
   history is still below the bound. *)

MCRwTxRequestAction(t) ==
    /\ Len(V1) < HistoryLimit
    /\ t \in Nums
    /\ t \notin RequestedTxs
    /\ V1' = Append(V1, [type |-> RwTxRequest, tx |-> t])
    /\ UNCHANGED V2

O2(t) == MCRwTxRequestAction(t)

----------------------------------------------------------------------------
(* The single node executes a previously requested transaction by
   appending it once to the ledger, under the current (only) branch
   view. Execution never touches the external history directly. *)

RwTxExecuteAction(t) ==
    /\ t \in RequestedTxs
    /\ t \notin ExecutedTxs
    /\ V2' = Append(V2, [view |-> FirstBranch, tx |-> t])
    /\ UNCHANGED V1

O4(t) == RwTxExecuteAction(t)

----------------------------------------------------------------------------
(* The node returns exactly one response for an executed request,
   reporting the ledger prefix it has observed and the transaction id
   (view, sequence number) at which the transaction was appended. *)

MCRwTxResponseAction(t) ==
    /\ Len(V1) < HistoryLimit
    /\ t \in ExecutedTxs
    /\ t \notin RespondedTxs
    /\ LET i == CHOOSE i \in 1..Len(V2) : V2[i].tx = t
       IN  V1' = Append(V1, [type |-> RwTxResponse,
                              tx |-> t,
                              observed |-> V2,
                              txID |-> [view |-> V2[i].view, seqnum |-> i]])
    /\ UNCHANGED V2

O3(t) == MCRwTxResponseAction(t)

----------------------------------------------------------------------------
(* The node reports a transaction committed only if the client already
   learned a transaction id for it (via a prior response) and the
   latest ledger still carries the same view-tagged entry at that
   sequence number -- i.e. no rollback ever invalidated it -- and the
   external history bound still permits recording the reply. *)

MCStatusCommittedResponseAction(t) ==
    /\ Len(V1) < HistoryLimit
    /\ \E j \in ResponseIndices :
          /\ V1[j].tx = t
          /\ LET txid == V1[j].txID
             IN  /\ txid.seqnum \in 1..Len(V2)
                 /\ V2[txid.seqnum].view = txid.view
                 /\ V2[txid.seqnum].tx = t
                 /\ V1' = Append(V1, [type |-> TxStatusReceived,
                                       tx |-> t,
                                       txID |-> txid,
                                       status |-> CommittedStatus])
    /\ UNCHANGED V2

O5(t) == MCStatusCommittedResponseAction(t)

----------------------------------------------------------------------------
(* Next / Spec for the bounded, single-node instantiation. RwTxExecuteAction
   (O4) is granted no fairness; the client-observable actions are weakly
   fair so that submitted, executed work is eventually observed. *)

MCNextSingleNodeAction ==
    \/ \E t \in Nums : MCRwTxRequestAction(t)
    \/ \E t \in Nums : RwTxExecuteAction(t)
    \/ \E t \in Nums : MCRwTxResponseAction(t)
    \/ \E t \in Nums : MCStatusCommittedResponseAction(t)

MCSpecSingleNode ==
    /\ Init
    /\ [][MCNextSingleNodeAction]_vars
    /\ WF_vars(\E t \in Nums : MCRwTxRequestAction(t))
    /\ WF_vars(\E t \in Nums : MCRwTxResponseAction(t))
    /\ WF_vars(\E t \in Nums : MCStatusCommittedResponseAction(t))

----------------------------------------------------------------------------
(* Append-only branch monotonicity: the ledger only ever stays the same
   or grows by exactly one entry that extends it. *)

LedgersMonoStep == \/ V2' = V2
                    \/ /\ Len(V2') = Len(V2) + 1
                       /\ IsPrefix(V2, V2')

LedgersMonoProp == [][LedgersMonoStep]_V2

----------------------------------------------------------------------------
(* Safety properties over the external history. *)

(* Every response or status reply's transaction was requested earlier. *)
AllReceivedIsFirstSentInv ==
    \A i \in ResponseIndices \cup StatusIndices :
        \E j \in RequestIndices : /\ j < i
                                   /\ V1[j].tx = V1[i].tx

(* Every committed status reply's transaction was already observed by a
   matching earlier response (with the same transaction id). *)
AllCommittedObservedInv ==
    \A i \in StatusIndices :
        V1[i].status = CommittedStatus =>
            \E j \in ResponseIndices : /\ j < i
                                        /\ V1[j].tx = V1[i].tx
                                        /\ V1[j].txID = V1[i].txID

(* Every ledger entry that appears in a response's observed prefix
   corresponds to a transaction that was actually requested. *)
OnlyObserveSentRequestsInv ==
    \A i \in ResponseIndices :
        \A k \in 1..Len(V1[i].observed) :
            V1[i].observed[k].tx \in RequestedTxs

(* The ledger appends each transaction at most once. *)
UniqueTxsInv ==
    \A i, j \in 1..Len(V2) : (V2[i].tx = V2[j].tx) => i = j

(* A reported transaction id (view, sequence number) always identifies
   the same underlying transaction. *)
UniqueTxIdsInv ==
    \A i, j \in ResponseIndices \cup StatusIndices :
        (V1[i].txID = V1[j].txID) => V1[i].tx = V1[j].tx

(* A given transaction is always reported at the same sequence number. *)
UniqueSeqNumsInv ==
    \A i, j \in ResponseIndices \cup StatusIndices :
        (V1[i].tx = V1[j].tx) => V1[i].txID.seqnum = V1[j].txID.seqnum

(* Once a transaction's status is reported, it is reported consistently
   every time (no flip-flopping between committed and invalid). *)
CommittedOrInvalidStrongInv ==
    \A i, j \in StatusIndices :
        (V1[i].tx = V1[j].tx) => V1[i].status = V1[j].status

(* Every two observed ledger prefixes reported to clients are comparable,
   i.e. they come from a single, totally ordered ledger history. *)
RwSerializableInv ==
    \A i, j \in ResponseIndices :
        \/ IsPrefix(V1[i].observed, V1[j].observed)
        \/ IsPrefix(V1[j].observed, V1[i].observed)

(* For every committed transaction, the ledger prefix that was observed
   in its response remains a prefix of the current ledger. *)
CommittedRwSerializableInv ==
    \A i \in StatusIndices :
        V1[i].status = CommittedStatus =>
            \E j \in ResponseIndices : /\ j < i
                                        /\ V1[j].tx = V1[i].tx
                                        /\ IsPrefix(V1[j].observed, V2)

(* The single-node model never produces an invalid status. *)
InvalidNotObservedInv ==
    \A i \in StatusIndices : V1[i].status # InvalidStatus

(* No transaction ever carries both an invalid and a committed status. *)
InvalidNotObservedByCommittedInv ==
    \A i, j \in StatusIndices :
        (V1[i].tx = V1[j].tx /\ V1[i].status = InvalidStatus) =>
            V1[j].status # CommittedStatus

(* Each transaction is observed (responded to) at most once. *)
AtMostOnceObservedInv ==
    \A i, j \in ResponseIndices : (V1[i].tx = V1[j].tx) => i = j

----------------------------------------------------------------------------
(* Debug invariant: written so that its violation witnesses a reachable
   state in which some transaction has been reported committed. *)
SomeCommittedTxDebugInv ==
    ~ \E i \in StatusIndices : V1[i].status = CommittedStatus

============================================================================
