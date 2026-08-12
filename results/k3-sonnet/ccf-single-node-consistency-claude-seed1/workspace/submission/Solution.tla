---------------------------- MODULE Solution ----------------------------
(* Bounded single-node Microsoft CCF service, no view changes.
   V1 is the external, ordered client-observable history of requests,
   responses, and status replies. V2 is the single-node append-only
   ledger branch. *)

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
(* Bounded domains. Every transaction number that can ever be requested
   occupies one slot of the length-bounded history V1, so the set of
   transaction numbers is bounded by HistoryLimit. *)

TxNumbers == 1..HistoryLimit
Views == {FirstBranch}
SeqNums == 1..HistoryLimit
TxIds == [view: Views, seq: SeqNums]

----------------------------------------------------------------------------
(* Helpers over the ledger V2. Each ledger entry records the transaction
   number executed and the (single, unchanging) branch view it was
   executed under. *)

ExecutedTxs(v2) == {v2[i].tx : i \in DOMAIN v2}

----------------------------------------------------------------------------
(* Helpers over the external history V1. *)

SentTxs(v1) == {v1[i].tx : i \in {j \in DOMAIN v1 : v1[j].type = RwTxRequest}}

RespondedTxs(v1) == {v1[i].tx : i \in {j \in DOMAIN v1 : v1[j].type = RwTxResponse}}

IsPrefix(p, q) == /\ Len(p) <= Len(q)
                   /\ p = SubSeq(q, 1, Len(p))

IsCommitted(v1, t) ==
    \E k \in DOMAIN v1 :
        /\ v1[k].type = TxStatusReceived
        /\ v1[k].tx = t
        /\ v1[k].status = CommittedStatus

----------------------------------------------------------------------------
(* Initial state: both the external history and the ledger start empty. *)

Init ==
    /\ V1 = <<>>
    /\ V2 = <<>>

----------------------------------------------------------------------------
(* O2 / MCRwTxRequestAction: submit a read-write request while the
   external history is below the bound. The request receives a fresh
   transaction number, i.e. one never sent before. *)

MCRwTxRequestAction ==
    /\ Len(V1) < HistoryLimit
    /\ \E t \in TxNumbers :
        /\ t \notin SentTxs(V1)
        /\ V1' = Append(V1, [type |-> RwTxRequest, tx |-> t])
    /\ UNCHANGED V2

(* O4 / RwTxExecuteAction: execution appends a requested transaction to
   the single ledger branch, exactly once. This action has no fairness
   requirement and is not itself bounded by the external history length,
   since it never appends to V1. *)

RwTxExecuteAction ==
    /\ \E t \in TxNumbers :
        /\ t \in SentTxs(V1)
        /\ t \notin ExecutedTxs(V2)
        /\ V2' = Append(V2, [tx |-> t, view |-> FirstBranch])
    /\ UNCHANGED V1

(* O3 / MCRwTxResponseAction: return one response for an executed
   request, within the history bound. The response reports the observed
   transaction prefix (the ledger, in order, up to and including the
   executed entry) and the transaction id formed from view and sequence
   number. At most one response is ever produced per transaction. *)

MCRwTxResponseAction ==
    /\ Len(V1) < HistoryLimit
    /\ \E s \in DOMAIN V2 :
        /\ V2[s].tx \notin RespondedTxs(V1)
        /\ V1' = Append(V1, [type |-> RwTxResponse,
                              tx |-> V2[s].tx,
                              prefix |-> [k \in 1..s |-> V2[k].tx],
                              txID |-> [view |-> V2[s].view, seq |-> s]])
    /\ UNCHANGED V2

(* O5 / MCStatusCommittedResponseAction: a later status reply reports a
   transaction committed only when the latest ledger still contains the
   same view-tagged entry at that sequence number, and the history bound
   permits recording the reply. The reply is only issued for a
   transaction that already received a response. *)

MCStatusCommittedResponseAction ==
    /\ Len(V1) < HistoryLimit
    /\ \E i \in DOMAIN V1 :
        /\ V1[i].type = RwTxResponse
        /\ LET t == V1[i].tx
               txID == V1[i].txID
           IN /\ txID.seq \in DOMAIN V2
              /\ V2[txID.seq] = [tx |-> t, view |-> txID.view]
              /\ V1' = Append(V1, [type |-> TxStatusReceived,
                                    tx |-> t,
                                    txID |-> txID,
                                    status |-> CommittedStatus])
    /\ UNCHANGED V2

----------------------------------------------------------------------------
MCNextSingleNodeAction ==
    \/ MCRwTxRequestAction
    \/ RwTxExecuteAction
    \/ MCRwTxResponseAction
    \/ MCStatusCommittedResponseAction

(* No view change, crash, rollback, or Byzantine behavior is modeled, and
   O4 (RwTxExecuteAction) is given no fairness, so the specification is a
   plain safety spec. *)

MCSpecSingleNode == Init /\ [][MCNextSingleNodeAction]_vars

----------------------------------------------------------------------------
(* Typing. *)

V1EntryOK(e) ==
    \/ /\ e.type = RwTxRequest
       /\ DOMAIN e = {"type", "tx"}
       /\ e.tx \in TxNumbers
    \/ /\ e.type = RwTxResponse
       /\ DOMAIN e = {"type", "tx", "prefix", "txID"}
       /\ e.tx \in TxNumbers
       /\ e.prefix \in Seq(TxNumbers)
       /\ e.txID \in TxIds
    \/ /\ e.type = TxStatusReceived
       /\ DOMAIN e = {"type", "tx", "txID", "status"}
       /\ e.tx \in TxNumbers
       /\ e.txID \in TxIds
       /\ e.status \in {CommittedStatus, InvalidStatus}

TypeOK == \A i \in DOMAIN V1 : V1EntryOK(V1[i])

LedgerTypeOK == \A i \in DOMAIN V2 : V2[i] \in [tx: TxNumbers, view: Views]

(* Append-only branch monotonicity: the ledger only ever grows by
   appending entries, never by truncation or rollback. *)

LedgersMonoProp == \E d \in Seq([tx: TxNumbers, view: Views]) : V2' = V2 \o d

----------------------------------------------------------------------------
(* Safety properties. *)

(* Everything received (a response or a status reply) was first sent as a
   request earlier in the history. *)
AllReceivedIsFirstSentInv ==
    \A i \in DOMAIN V1 :
        (V1[i].type \in {RwTxResponse, TxStatusReceived}) =>
            \E j \in DOMAIN V1 :
                /\ j < i
                /\ V1[j].type = RwTxRequest
                /\ V1[j].tx = V1[i].tx

(* Every committed status reply corresponds to a transaction that was
   already observed via a response. *)
AllCommittedObservedInv ==
    \A i \in DOMAIN V1 :
        (V1[i].type = TxStatusReceived /\ V1[i].status = CommittedStatus) =>
            \E j \in DOMAIN V1 : V1[j].type = RwTxResponse /\ V1[j].tx = V1[i].tx

(* A response only ever observes transactions that were actually sent as
   requests, both as its own transaction and throughout its prefix. *)
OnlyObserveSentRequestsInv ==
    \A i \in DOMAIN V1 :
        V1[i].type = RwTxResponse =>
            /\ V1[i].tx \in SentTxs(V1)
            /\ \A k \in DOMAIN V1[i].prefix : V1[i].prefix[k] \in SentTxs(V1)

(* Requested transaction numbers are unique, and each transaction is
   executed at most once on the ledger. *)
UniqueTxsInv ==
    /\ \A i, j \in DOMAIN V1 :
        (V1[i].type = RwTxRequest /\ V1[j].type = RwTxRequest /\ V1[i].tx = V1[j].tx) => i = j
    /\ \A i, j \in DOMAIN V2 : V2[i].tx = V2[j].tx => i = j

(* Distinct responses carry distinct transaction ids. *)
UniqueTxIdsInv ==
    \A i, j \in DOMAIN V1 :
        (V1[i].type = RwTxResponse /\ V1[j].type = RwTxResponse /\ V1[i].txID = V1[j].txID) => i = j

(* Distinct responses carry distinct sequence numbers. *)
UniqueSeqNumsInv ==
    \A i, j \in DOMAIN V1 :
        (V1[i].type = RwTxResponse /\ V1[j].type = RwTxResponse /\ V1[i].txID.seq = V1[j].txID.seq) => i = j

(* No rollback, truncation, or invalid status is possible in the
   single-node model: every status reply is exactly Committed. *)
CommittedOrInvalidStrongInv ==
    \A i \in DOMAIN V1 : V1[i].type = TxStatusReceived => V1[i].status = CommittedStatus

(* All observed prefixes are totally ordered by the prefix relation, i.e.
   consistent with a single serial execution order. *)
RwSerializableInv ==
    \A i, j \in DOMAIN V1 :
        (V1[i].type = RwTxResponse /\ V1[j].type = RwTxResponse) =>
            \/ IsPrefix(V1[i].prefix, V1[j].prefix)
            \/ IsPrefix(V1[j].prefix, V1[i].prefix)

(* The same total order holds restricted to committed transactions. *)
CommittedRwSerializableInv ==
    \A i, j \in DOMAIN V1 :
        (/\ V1[i].type = RwTxResponse /\ IsCommitted(V1, V1[i].tx)
         /\ V1[j].type = RwTxResponse /\ IsCommitted(V1, V1[j].tx)) =>
            \/ IsPrefix(V1[i].prefix, V1[j].prefix)
            \/ IsPrefix(V1[j].prefix, V1[i].prefix)

(* No status reply ever reports InvalidStatus. *)
InvalidNotObservedInv ==
    \A i \in DOMAIN V1 : V1[i].type = TxStatusReceived => V1[i].status # InvalidStatus

(* No transaction is both committed and invalid. *)
InvalidNotObservedByCommittedInv ==
    \A i \in DOMAIN V1 :
        (V1[i].type = TxStatusReceived /\ V1[i].status = CommittedStatus) =>
            ~ \E j \in DOMAIN V1 :
                /\ V1[j].type = TxStatusReceived
                /\ V1[j].tx = V1[i].tx
                /\ V1[j].status = InvalidStatus

(* Each transaction receives at most one response. *)
AtMostOnceObservedInv ==
    \A i, j \in DOMAIN V1 :
        (V1[i].type = RwTxResponse /\ V1[j].type = RwTxResponse /\ V1[i].tx = V1[j].tx) => i = j

----------------------------------------------------------------------------
(* Debug invariant asserting the negation of reachability; TLC exhibiting
   a counterexample confirms that a committed transaction is reachable. *)

SomeCommittedTxDebugInv ==
    ~ \E i \in DOMAIN V1 : V1[i].type = TxStatusReceived /\ V1[i].status = CommittedStatus

============================================================================
