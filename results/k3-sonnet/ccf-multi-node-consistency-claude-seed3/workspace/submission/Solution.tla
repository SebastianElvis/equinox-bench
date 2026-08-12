---------------------------- MODULE Solution ----------------------------
(* Bounded model of the externally visible transaction consistency of a  *)
(* Microsoft CCF-style service.  V1 is the ordered external trace of     *)
(* read-write requests, responses and transaction-status replies.  V2 is *)
(* the sequence of ledger branches (one per view), each an append-only   *)
(* sequence of entries tagged with the view under which they were first  *)
(* written and, optionally, the read-write request they carry.           *)
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS
    RwTxRequest, RwTxResponse, RoTxRequest, RoTxResponse, TxStatusReceived,
    CommittedStatus, InvalidStatus,
    FirstBranch, HistoryLimit, ViewLimit

ASSUME FirstBranch \in 1..ViewLimit
ASSUME HistoryLimit \in Nat \ {0}
ASSUME ViewLimit \in Nat \ {0}

VARIABLES V1, V2

vars == <<V1, V2>>

----------------------------------------------------------------------------
(* Values *)

NoTxn == 0

RequestId == 1..HistoryLimit

MaxSet(S) == CHOOSE m \in S : \A x \in S : x <= m

IsPrefix(s, t) == /\ Len(s) <= Len(t)
                   /\ \A i \in 1..Len(s) : s[i] = t[i]

----------------------------------------------------------------------------
(* Types *)

LedgerEntryType == [view: 1..ViewLimit, tx: RequestId \cup {NoTxn}]

LedgerTypeOK == V2 \in Seq(Seq(LedgerEntryType))

V1EntryType ==
      [type: {RwTxRequest}, tx: RequestId]
  \cup [type: {RoTxRequest}, tx: RequestId]
  \cup [type: {RwTxResponse}, tx: RequestId, view: 1..ViewLimit, seq: 1..HistoryLimit]
  \cup [type: {RoTxResponse}, tx: RequestId, view: 1..ViewLimit, seq: 1..HistoryLimit]
  \cup [type: {TxStatusReceived}, tx: RequestId, view: 1..ViewLimit, seq: 1..HistoryLimit,
        status: {CommittedStatus, InvalidStatus}]

TypeOK == /\ V1 \in Seq(V1EntryType)
          /\ LedgerTypeOK

----------------------------------------------------------------------------
(* Derived history facts, computed from V1 / V2 rather than kept in extra
   state variables, since V1 and V2 are the only modeled variables. *)

SubmittedIds == {V1[i].tx : i \in {j \in 1..Len(V1) : V1[j].type = RwTxRequest}}

ExecutedIds == {V2[b][p].tx : <<b, p>> \in
                    {<<bb, pp>> \in (1..Len(V2)) \X (1..HistoryLimit) : pp <= Len(V2[bb])}}
               \ {NoTxn}

RespondedIds == {V1[i].tx : i \in {j \in 1..Len(V1) : V1[j].type = RwTxResponse}}

StatusedIds == {V1[i].tx : i \in {j \in 1..Len(V1) : V1[j].type = TxStatusReceived}}

CommittedEntries == {V1[i] : i \in {j \in 1..Len(V1) :
                        V1[j].type = TxStatusReceived /\ V1[j].status = CommittedStatus}}

(* Total number of genuinely fresh ledger entries ever appended, across all
   branches. Entries copied forward by TruncateLedgerAction keep the view
   tag of the branch that first wrote them, which is always strictly below
   the index of any later branch, so an entry counts as "fresh" for branch
   b exactly when it is tagged with view = b. This single global counter
   is what HistoryLimit bounds, keeping the state space finite regardless
   of how the fresh entries are distributed across branches. *)
GlobalFreshCount ==
    Cardinality({<<b, p>> \in (1..Len(V2)) \X (1..HistoryLimit) :
                    /\ p <= Len(V2[b])
                    /\ V2[b][p].view = b})

----------------------------------------------------------------------------
(* Actions *)

RwTxRequestAction ==
    /\ Len(V1) < HistoryLimit
    /\ SubmittedIds \ RespondedIds = {}
    /\ V1' = Append(V1, [type |-> RwTxRequest, tx |-> Cardinality(SubmittedIds) + 1])
    /\ UNCHANGED V2

RwTxExecuteAction ==
    /\ GlobalFreshCount < HistoryLimit
    /\ \E r \in SubmittedIds \ ExecutedIds :
         \E b \in 1..Len(V2) :
              V2' = [V2 EXCEPT ![b] = Append(V2[b], [view |-> b, tx |-> r])]
    /\ UNCHANGED V1

RwTxResponseAction ==
    /\ Len(V1) < HistoryLimit
    /\ \E r \in ExecutedIds \ RespondedIds :
         \E b \in 1..Len(V2) :
              \E p \in 1..Len(V2[b]) :
                   /\ V2[b][p].tx = r
                   /\ V1' = Append(V1, [type |-> RwTxResponse, tx |-> r, view |-> b, seq |-> p])
    /\ UNCHANGED V2

StatusCommittedResponseAction ==
    /\ Len(V1) < HistoryLimit
    /\ \E i \in 1..Len(V1) :
         /\ V1[i].type = RwTxResponse
         /\ LET r == V1[i].tx
                v == V1[i].view
                s == V1[i].seq
                top == V2[Len(V2)]
            IN  /\ V1[i].tx \notin StatusedIds
                /\ Len(top) >= s
                /\ top[s].view = v
                /\ top[s].tx = r
                /\ V1' = Append(V1, [type |-> TxStatusReceived, tx |-> r, view |-> v,
                                      seq |-> s, status |-> CommittedStatus])
    /\ UNCHANGED V2

AppendOtherTxnAction ==
    /\ GlobalFreshCount < HistoryLimit
    /\ \E b \in 1..Len(V2) :
         V2' = [V2 EXCEPT ![b] = Append(V2[b], [view |-> b, tx |-> NoTxn])]
    /\ UNCHANGED V1

(* General (unbounded-view) leader-election action: pick any branch that
   contains every currently committed entry, retain a prefix no shorter
   than the highest committed sequence number, and append it as a new
   view.  Existing branches are never mutated. *)
TruncateLedgerAction ==
    \E b \in 1..Len(V2) :
        LET committed == CommittedEntries
            commitSeq == IF committed = {} THEN 0 ELSE MaxSet({e.seq : e \in committed})
        IN  /\ Len(V2[b]) >= commitSeq
            /\ \A e \in committed : V2[b][e.seq] = [view |-> e.view, tx |-> e.tx]
            /\ \E k \in commitSeq..Len(V2[b]) :
                    V2' = Append(V2, SubSeq(V2[b], 1, k))
            /\ UNCHANGED V1

(* General (unbounded-history) invalidation action: a response may be
   ruled invalid once its transaction can never again be the entry the
   highest-view branch holds at its recorded sequence number. *)
StatusInvalidResponseAction ==
    \E i \in 1..Len(V1) :
        /\ V1[i].type = RwTxResponse
        /\ LET r == V1[i].tx
               v == V1[i].view
               s == V1[i].seq
               top == V2[Len(V2)]
               topView == Len(V2)
               committed == CommittedEntries
           IN  /\ r \notin StatusedIds
               /\ \/ \E e \in committed : e.seq = s /\ e.view # v
                  \/ \E e \in committed : e.view > v /\ e.seq < s
                  \/ (Len(top) < s /\ topView > v)
               /\ V1' = Append(V1, [type |-> TxStatusReceived, tx |-> r, view |-> v,
                                     seq |-> s, status |-> InvalidStatus])
        /\ UNCHANGED V2

(* Bounded checker variants: additionally enforce the view and history
   limits used by the model checker. *)
MCTruncateLedgerAction ==
    /\ Len(V2) < ViewLimit
    /\ TruncateLedgerAction

MCStatusInvalidResponseAction ==
    /\ Len(V1) < HistoryLimit
    /\ StatusInvalidResponseAction

----------------------------------------------------------------------------
(* Bounded multi-node checker specification *)

Init == /\ V1 = <<>>
        /\ V2 = [i \in 1..FirstBranch |-> <<>>]

MCNextMultiNodeAction ==
    \/ RwTxRequestAction
    \/ RwTxExecuteAction
    \/ RwTxResponseAction
    \/ StatusCommittedResponseAction
    \/ AppendOtherTxnAction
    \/ MCTruncateLedgerAction
    \/ MCStatusInvalidResponseAction

Next == MCNextMultiNodeAction

MCSpecMultiNode == Init /\ [][MCNextMultiNodeAction]_vars

----------------------------------------------------------------------------
(* Properties *)

LedgersMonoProp ==
    [][ V2' = V2 \/ (Len(V2') >= Len(V2) /\ \A i \in 1..Len(V2) : IsPrefix(V2[i], V2'[i])) ]_vars

CommittedNeverInvalid ==
    \A i, j \in 1..Len(V1) :
        (V1[i].type = TxStatusReceived /\ V1[i].status = CommittedStatus
            /\ V1[j].type = TxStatusReceived /\ V1[j].tx = V1[i].tx)
        => V1[j].status = CommittedStatus

InvalidNeverCommitted ==
    \A i, j \in 1..Len(V1) :
        (V1[i].type = TxStatusReceived /\ V1[i].status = InvalidStatus
            /\ V1[j].type = TxStatusReceived /\ V1[j].tx = V1[i].tx)
        => V1[j].status = InvalidStatus

CommittedCompatiblePrefixes ==
    \A i, j \in 1..Len(V1) :
        (V1[i].type = TxStatusReceived /\ V1[i].status = CommittedStatus
            /\ V1[j].type = TxStatusReceived /\ V1[j].status = CommittedStatus
            /\ V1[i].seq = V1[j].seq)
        => (V1[i].view = V1[j].view /\ V1[i].tx = V1[j].tx)

ViewChangeRetainsCommitted ==
    \A i \in 1..Len(V1) :
        (V1[i].type = TxStatusReceived /\ V1[i].status = CommittedStatus
            /\ Len(V2[Len(V2)]) >= V1[i].seq)
        => /\ V2[Len(V2)][V1[i].seq].view = V1[i].view
           /\ V2[Len(V2)][V1[i].seq].tx = V1[i].tx

============================================================================
