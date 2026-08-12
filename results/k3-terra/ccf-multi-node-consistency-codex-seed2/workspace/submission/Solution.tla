---------------- MODULE Solution ----------------
\* This module models the external CCF transaction history.

EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS RwTxRequest, RwTxResponse, RoTxRequest, RoTxResponse,
          TxStatusReceived, CommittedStatus, InvalidStatus,
          FirstBranch, HistoryLimit, ViewLimit

VARIABLES V1, V2

vars == <<V1, V2>>

\* NoTx marks a ledger entry for an unrelated transaction.
NoTx == 0

\* Request numbers are finite in the bounded model.
TxNumbers == 1..HistoryLimit

\* A transaction identifier is <<view, sequence number>>.
TxId(v, n) == <<v, n>>

TxIdSet == (1..Len(V2)) \X TxNumbers

\* A history prefix can contain only values already in V1.
HistoryValues == { V1[i] : i \in 1..Len(V1) }

RequestRecords ==
    [kind : {RwTxRequest, RoTxRequest},
     tx   : TxNumbers]

ResponseRecords ==
    [kind   : {RwTxResponse, RoTxResponse},
     tx     : TxNumbers,
     prefix : Seq(HistoryValues),
     txid   : TxIdSet]

StatusRecords ==
    [kind   : {TxStatusReceived},
     txid   : TxIdSet,
     status : {CommittedStatus, InvalidStatus}]

HistoryRecords == RequestRecords \cup ResponseRecords \cup StatusRecords

LedgerEntryRecords ==
    [view   : 1..Len(V2),
     tx     : TxNumbers \cup {NoTx},
     prefix : Seq(HistoryValues)]

RequestRecord(t) ==
    [kind |-> RwTxRequest, tx |-> t]

ResponseRecord(t, h, tid) ==
    [kind   |-> RwTxResponse,
     tx     |-> t,
     prefix |-> h,
     txid   |-> tid]

StatusRecord(tid, result) ==
    [kind   |-> TxStatusReceived,
     txid   |-> tid,
     status |-> result]

LedgerEntry(v, t, h) ==
    [view   |-> v,
     tx     |-> t,
     prefix |-> h]

OtherEntry(v) == LedgerEntry(v, NoTx, <<>>)

\* These sets use only records for which the selected fields exist.
Requests ==
    { V1[i] : i \in 1..Len(V1), V1[i].kind = RwTxRequest }

Responses ==
    { V1[i] : i \in 1..Len(V1), V1[i].kind = RwTxResponse }

StatusReplies ==
    { V1[i] : i \in 1..Len(V1), V1[i].kind = TxStatusReceived }

RequestIds == { r.tx : r \in Requests }

RespondedIds == { r.tx : r \in Responses }

CommittedReplies ==
    { s \in StatusReplies : s.status = CommittedStatus }

InvalidReplies ==
    { s \in StatusReplies : s.status = InvalidStatus }

CommittedIds == { s.txid : s \in CommittedReplies }

InvalidIds == { s.txid : s \in InvalidReplies }

CommittedResponses ==
    { r \in Responses : r.txid \in CommittedIds }

\* An executed request remains in an old branch after a fork.
ExecutedIds ==
    { V2[b][n].tx : b \in 1..Len(V2),
                       n \in 1..Len(V2[b]),
                       V2[b][n].tx # NoTx }

BranchNumbers == 1..Len(V2)

CurrentBranch == V2[Len(V2)]

TakePrefix(s, n) ==
    IF n = 0 THEN <<>> ELSE SubSeq(s, 1, n)

IsPrefix(s, t) ==
    /\ Len(s) <= Len(t)
    /\ \A i \in 1..Len(s) : s[i] = t[i]

CompatiblePrefixes(s, t) == IsPrefix(s, t) \/ IsPrefix(t, s)

EntryMatches(branch, tid, t) ==
    /\ tid[2] \in 1..Len(V2[branch])
    /\ V2[branch][tid[2]].view = tid[1]
    /\ V2[branch][tid[2]].tx = t

CurrentEntryMatches(tid, t) == EntryMatches(Len(V2), tid, t)

BranchHasCommittedEntries(branch) ==
    \A r \in CommittedResponses : EntryMatches(branch, r.txid, r.tx)

PrefixRetainsCommittedEntries(n) ==
    \A r \in CommittedResponses : r.txid[2] <= n

\* An old transaction cannot occur again after a fork removes its position.
OverwrittenInCurrentBranch(r) ==
    /\ r.txid[2] \in 1..Len(CurrentBranch)
    /\ ~CurrentEntryMatches(r.txid, r.tx)

BypassedByCommittedView(r) ==
    /\ ~CurrentEntryMatches(r.txid, r.tx)
    /\ \E c \in CommittedResponses : c.txid[1] > r.txid[1]

FuturePositionRuledOut(r) ==
    /\ r.txid[1] < Len(V2)
    /\ r.txid[2] > Len(CurrentBranch)

MayBeInvalid(r) ==
    OverwrittenInCurrentBranch(r)
    \/ BypassedByCommittedView(r)
    \/ FuturePositionRuledOut(r)

\* Every branch can only grow by appending entries.
LedgersMonoProp ==
    /\ Len(V2) <= Len(V2')
    /\ \A b \in 1..Len(V2) : IsPrefix(V2[b], V2'[b])

LedgerTypeOK ==
    /\ V2 \in Seq(Seq(LedgerEntryRecords))
    /\ \A b \in BranchNumbers :
          \A n \in 1..Len(V2[b]) : V2[b][n].view <= b

TypeOK ==
    /\ V1 \in Seq(HistoryRecords)
    /\ LedgerTypeOK

\* These predicates state the imported external-history safety conditions.
CommittedNeverInvalid == CommittedIds \cap InvalidIds = {}

InvalidNeverCommitted == InvalidIds \cap CommittedIds = {}

CommittedObservationsCompatible ==
    \A r \in CommittedResponses :
      \A q \in CommittedResponses :
        CompatiblePrefixes(r.prefix, q.prefix)

CommittedEntriesInCurrentBranch ==
    \A r \in CommittedResponses : CurrentEntryMatches(r.txid, r.tx)

ExternalHistoryInvariants ==
    /\ CommittedNeverInvalid
    /\ InvalidNeverCommitted
    /\ CommittedObservationsCompatible
    /\ CommittedEntriesInCurrentBranch

Safety == ExternalHistoryInvariants

\* Submit a request with the next monotonically assigned number.
RwTxRequestAction ==
    /\ Len(V1) < HistoryLimit
    /\ Cardinality(RequestIds) < HistoryLimit
    /\ V1' = Append(V1, RequestRecord(Cardinality(RequestIds) + 1))
    /\ UNCHANGED V2

\* Execute each request once.  The entry stores its observed history prefix.
RwTxExecuteAction ==
    \E t \in RequestIds \ ExecutedIds :
      \E b \in BranchNumbers :
        /\ Len(V2[b]) < HistoryLimit
        /\ V1' = V1
        /\ V2' = [V2 EXCEPT ![b] = Append(@, LedgerEntry(b, t, V1))]

\* Return the result of one executed request once.
RwTxResponseAction ==
    \E b \in BranchNumbers :
      \E n \in 1..Len(V2[b]) :
        /\ V2[b][n].tx # NoTx
        /\ V2[b][n].tx \in RequestIds
        /\ V2[b][n].tx \notin RespondedIds
        /\ Len(V1) < HistoryLimit
        /\ V1' = Append(V1,
                    ResponseRecord(V2[b][n].tx,
                                   V2[b][n].prefix,
                                   TxId(V2[b][n].view, n)))
        /\ UNCHANGED V2

\* A committed reply needs the same transaction in the highest-view branch.
StatusCommittedResponseAction ==
    \E r \in Responses :
      /\ CurrentEntryMatches(r.txid, r.tx)
      /\ r.txid \notin InvalidIds
      /\ Len(V1) < HistoryLimit
      /\ V1' = Append(V1, StatusRecord(r.txid, CommittedStatus))
      /\ UNCHANGED V2

\* Other ledger entries change sequence numbers but not the external history.
AppendOtherTxnAction ==
    \E b \in BranchNumbers :
      /\ Len(V2[b]) < HistoryLimit
      /\ UNCHANGED V1
      /\ V2' = [V2 EXCEPT ![b] = Append(@, OtherEntry(b))]

\* Elect a new leader from a branch that retains all committed entries.
TruncateLedgerAction ==
    \E b \in BranchNumbers :
      \E n \in 0..Len(V2[b]) :
        /\ BranchHasCommittedEntries(b)
        /\ PrefixRetainsCommittedEntries(n)
        /\ UNCHANGED V1
        /\ V2' = Append(V2, TakePrefix(V2[b], n))

\* Report an invalid result only after the old identifier is ruled out.
StatusInvalidResponseAction ==
    \E r \in Responses :
      /\ r.txid \notin CommittedIds
      /\ MayBeInvalid(r)
      /\ V1' = Append(V1, StatusRecord(r.txid, InvalidStatus))
      /\ UNCHANGED V2

\* These actions add the bounds used by the model checker.
MCTruncateLedgerAction ==
    /\ Len(V2) < FirstBranch + ViewLimit
    /\ TruncateLedgerAction

MCStatusInvalidResponseAction ==
    /\ Len(V1) < HistoryLimit
    /\ StatusInvalidResponseAction

MCNextMultiNodeAction ==
    RwTxRequestAction
    \/ RwTxExecuteAction
    \/ RwTxResponseAction
    \/ StatusCommittedResponseAction
    \/ AppendOtherTxnAction
    \/ MCTruncateLedgerAction
    \/ MCStatusInvalidResponseAction

Init ==
    /\ V1 = <<>>
    /\ V2 = [b \in 1..FirstBranch |-> <<>>]

Next == MCNextMultiNodeAction

MCSpecMultiNode == Init /\ [][MCNextMultiNodeAction]_vars

\* Public aliases used by the checker interface.
O1 == MCNextMultiNodeAction
O2 == MCSpecMultiNode
O3 == TypeOK
O4 == LedgersMonoProp

=============================================================================
