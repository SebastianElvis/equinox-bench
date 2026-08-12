---------------------------- MODULE Solution ----------------------------
(* Externally visible transaction consistency of a bounded multi-node CCF   *)
(* service.  V1 is the ordered external trace of read-write requests,      *)
(* responses and transaction-status replies.  V2 is the sequence of ledger *)
(* branches (one per view), each branch a sequence of entries tagged by    *)
(* the view in which they were written and, optionally, a transaction.     *)
EXTENDS Naturals, Sequences

CONSTANTS
    RwTxRequest, RwTxResponse, RoTxRequest, RoTxResponse, TxStatusReceived,
    CommittedStatus, InvalidStatus,
    FirstBranch, HistoryLimit, ViewLimit

VARIABLES V1, V2

vars == <<V1, V2>>

----------------------------------------------------------------------------
(* Helpers *)

NoTxn == "NoTxn"

Range(s) == { s[i] : i \in 1..Len(s) }

Max(S) == CHOOSE m \in S : \A x \in S : x <= m

RwRequested(v1, r) == \E i \in 1..Len(v1) : v1[i].type = RwTxRequest /\ v1[i].rid = r

RwResponded(v1, r) == \E i \in 1..Len(v1) : v1[i].type = RwTxResponse /\ v1[i].rid = r

RwCommitted(v1, r) ==
  \E i \in 1..Len(v1) :
    /\ v1[i].type = TxStatusReceived /\ v1[i].rid = r /\ v1[i].status = CommittedStatus

RwInvalidated(v1, r) ==
  \E i \in 1..Len(v1) :
    /\ v1[i].type = TxStatusReceived /\ v1[i].rid = r /\ v1[i].status = InvalidStatus

NumRwReq(v1) == Len(SelectSeq(v1, LAMBDA e : e.type = RwTxRequest))

ResponseOf(v1, r) == CHOOSE e \in Range(v1) : e.type = RwTxResponse /\ e.rid = r

Executed(v2, r) == \E b \in 1..Len(v2) : \E s \in 1..Len(v2[b]) : v2[b][s].txn = r

TxIdOf(v2, r) ==
  CHOOSE p \in [view : 1..ViewLimit, seq : 1..HistoryLimit] :
    \E b \in 1..Len(v2) :
      /\ p.seq <= Len(v2[b])
      /\ v2[b][p.seq].view = p.view
      /\ v2[b][p.seq].txn = r

ContainsAllCommitted(v1, v2, b) ==
  \A i \in 1..Len(v1) :
    (v1[i].type = TxStatusReceived /\ v1[i].status = CommittedStatus) =>
      (/\ v1[i].seq <= Len(v2[b])
       /\ v2[b][v1[i].seq] = [view |-> v1[i].view, txn |-> v1[i].rid])

CommittedSeqsInBranch(v1, v2, b) ==
  { v1[k].seq :
      k \in { k \in 1..Len(v1) :
                /\ v1[k].type = TxStatusReceived
                /\ v1[k].status = CommittedStatus
                /\ v1[k].seq <= Len(v2[b])
                /\ v2[b][v1[k].seq] = [view |-> v1[k].view, txn |-> v1[k].rid] } }

CommitBound(v1, v2, b) ==
  LET S == CommittedSeqsInBranch(v1, v2, b) IN IF S = {} THEN 0 ELSE Max(S)

----------------------------------------------------------------------------
(* Actions *)

RwTxRequestAction ==
  /\ NumRwReq(V1) < HistoryLimit
  /\ V1' = Append(V1, [type |-> RwTxRequest, rid |-> NumRwReq(V1) + 1])
  /\ UNCHANGED V2

RwTxExecuteAction(b, r) ==
  /\ b \in 1..Len(V2)
  /\ RwRequested(V1, r)
  /\ ~Executed(V2, r)
  /\ Len(V2[b]) < HistoryLimit
  /\ V2' = [V2 EXCEPT ![b] = Append(@, [view |-> b, txn |-> r])]
  /\ UNCHANGED V1

RwTxResponseAction(r) ==
  /\ RwRequested(V1, r)
  /\ ~RwResponded(V1, r)
  /\ Executed(V2, r)
  /\ LET tid == TxIdOf(V2, r)
     IN V1' = Append(V1, [type |-> RwTxResponse, rid |-> r, view |-> tid.view, seq |-> tid.seq])
  /\ UNCHANGED V2

AppendOtherTxnAction(b) ==
  /\ b \in 1..Len(V2)
  /\ Len(V2[b]) < HistoryLimit
  /\ V2' = [V2 EXCEPT ![b] = Append(@, [view |-> b, txn |-> NoTxn])]
  /\ UNCHANGED V1

StatusCommittedResponseAction(r) ==
  /\ RwResponded(V1, r)
  /\ ~RwInvalidated(V1, r)
  /\ LET resp == ResponseOf(V1, r)
         top  == V2[Len(V2)]
     IN /\ resp.seq <= Len(top)
        /\ top[resp.seq] = [view |-> resp.view, txn |-> r]
        /\ V1' = Append(V1, [type |-> TxStatusReceived, rid |-> r,
                              view |-> resp.view, seq |-> resp.seq, status |-> CommittedStatus])
  /\ UNCHANGED V2

StatusInvalidResponseAction(r) ==
  /\ RwResponded(V1, r)
  /\ ~RwCommitted(V1, r)
  /\ LET resp == ResponseOf(V1, r)
         top  == V2[Len(V2)]
     IN /\ \/ /\ resp.seq <= Len(top)
              /\ top[resp.seq] # [view |-> resp.view, txn |-> r]
           \/ /\ resp.seq > Len(top)
              /\ Len(V2) > resp.view
        /\ V1' = Append(V1, [type |-> TxStatusReceived, rid |-> r,
                              view |-> resp.view, seq |-> resp.seq, status |-> InvalidStatus])
  /\ UNCHANGED V2

TruncateLedgerAction(b, newLen) ==
  /\ b \in 1..Len(V2)
  /\ ContainsAllCommitted(V1, V2, b)
  /\ newLen \in CommitBound(V1, V2, b)..Len(V2[b])
  /\ V2' = Append(V2, SubSeq(V2[b], 1, newLen))
  /\ UNCHANGED V1

MCTruncateLedgerAction(b, newLen) ==
  /\ Len(V2) < ViewLimit
  /\ TruncateLedgerAction(b, newLen)

MCStatusInvalidResponseAction(r) ==
  /\ Len(V2) <= ViewLimit
  /\ StatusInvalidResponseAction(r)

----------------------------------------------------------------------------
(* Bounded multi-node checker transition relation *)

MCNextMultiNodeAction ==
  \/ RwTxRequestAction
  \/ \E b \in 1..Len(V2), r \in 1..HistoryLimit : RwTxExecuteAction(b, r)
  \/ \E r \in 1..HistoryLimit : RwTxResponseAction(r)
  \/ \E r \in 1..HistoryLimit : StatusCommittedResponseAction(r)
  \/ \E b \in 1..Len(V2) : AppendOtherTxnAction(b)
  \/ \E b \in 1..Len(V2), n \in 0..HistoryLimit : MCTruncateLedgerAction(b, n)
  \/ \E r \in 1..HistoryLimit : MCStatusInvalidResponseAction(r)

----------------------------------------------------------------------------
(* Top level spec *)

Init ==
  /\ V1 = <<>>
  /\ V2 = [i \in 1..FirstBranch |-> <<>>]

Next == MCNextMultiNodeAction

MCSpecMultiNode == Init /\ [][MCNextMultiNodeAction]_vars

----------------------------------------------------------------------------
(* Typing *)

V1EntryType ==
  UNION {
    [type : {RwTxRequest}, rid : 1..HistoryLimit],
    [type : {RwTxResponse}, rid : 1..HistoryLimit, view : 1..ViewLimit, seq : 1..HistoryLimit],
    [type : {RoTxRequest}, rid : 1..HistoryLimit],
    [type : {RoTxResponse}, rid : 1..HistoryLimit, view : 1..ViewLimit, seq : 1..HistoryLimit],
    [type : {TxStatusReceived}, rid : 1..HistoryLimit, view : 1..ViewLimit,
     seq : 1..HistoryLimit, status : {CommittedStatus, InvalidStatus}]
  }

TypeOK ==
  /\ Len(V1) <= 3 * HistoryLimit
  /\ \A i \in 1..Len(V1) : V1[i] \in V1EntryType

LedgerTypeOK ==
  /\ Len(V2) >= FirstBranch
  /\ Len(V2) <= ViewLimit
  /\ \A b \in 1..Len(V2) :
       /\ Len(V2[b]) <= HistoryLimit
       /\ \A p \in 1..Len(V2[b]) :
            /\ DOMAIN V2[b][p] = {"view", "txn"}
            /\ V2[b][p].view \in 1..ViewLimit
            /\ (V2[b][p].txn = NoTxn \/ V2[b][p].txn \in 1..HistoryLimit)

----------------------------------------------------------------------------
(* External-history safety properties *)

CommittedNeverInvalid ==
  \A i, j \in 1..Len(V1) :
    (/\ V1[i].type = TxStatusReceived /\ V1[i].status = CommittedStatus
     /\ V1[j].type = TxStatusReceived /\ V1[j].rid = V1[i].rid
     /\ j > i)
    => V1[j].status = CommittedStatus

InvalidNeverCommitted ==
  \A i, j \in 1..Len(V1) :
    (/\ V1[i].type = TxStatusReceived /\ V1[i].status = InvalidStatus
     /\ V1[j].type = TxStatusReceived /\ V1[j].rid = V1[i].rid
     /\ j > i)
    => V1[j].status = InvalidStatus

CommittedPrefixCompatible ==
  LET top == V2[Len(V2)] IN
  \A i \in 1..Len(V1) :
    (V1[i].type = TxStatusReceived /\ V1[i].status = CommittedStatus) =>
      (/\ V1[i].seq <= Len(top)
       /\ top[V1[i].seq] = [view |-> V1[i].view, txn |-> V1[i].rid])

ViewChangeRetainsCommitted ==
  \A b \in 1..Len(V2) :
    (b = Len(V2)) => ContainsAllCommitted(V1, V2, b)

----------------------------------------------------------------------------
(* Monotonicity of every existing branch across a step *)

IsPrefixSeq(s, t) == Len(s) <= Len(t) /\ \A k \in 1..Len(s) : s[k] = t[k]

LedgersMonoStep == \A b \in 1..Len(V2) : IsPrefixSeq(V2[b], V2'[b])

LedgersMonoProp == [][LedgersMonoStep]_V2

============================================================================
