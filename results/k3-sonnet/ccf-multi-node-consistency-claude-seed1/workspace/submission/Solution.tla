---------------------------- MODULE Solution ----------------------------
(*
  Bounded model of the externally visible transaction consistency of a
  Microsoft-CCF-style multi-node service.

  V1 is the ordered external trace of read-write requests, responses and
  transaction-status replies.  V2 is the sequence of ledger branches, one
  per view, each an append-only sequence of entries tagged by the view in
  which they were appended and (optionally) by the read-write request that
  produced them.
*)
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS
    RwTxRequest, RwTxResponse, RoTxRequest, RoTxResponse, TxStatusReceived,
    CommittedStatus, InvalidStatus,
    FirstBranch, HistoryLimit, ViewLimit

VARIABLES V1, V2

vars == <<V1, V2>>

----------------------------------------------------------------------------
(* Basic domains *)

MessageType == {RwTxRequest, RwTxResponse, RoTxRequest, RoTxResponse, TxStatusReceived}
Status      == {CommittedStatus, InvalidStatus}

\* A sentinel tag for ledger entries created by unrelated (non-modelled)
\* txns.  Request identifiers are the (1-based) positions of their request
\* in V1, so 0 is never a real identifier and can serve as the sentinel,
\* keeping every typed set a plain (non-mixed-type) integer range.
NoTx == 0

\* All identifiers, views and sequence numbers are bounded by the checker
\* limits, so typing can use finite ranges instead of Nat.  Request
\* identifiers are V1 positions; since requests, responses and status
\* replies are each capped at HistoryLimit independently, a position can be
\* up to three times HistoryLimit.
IdRange   == 0..(3 * HistoryLimit)
RidRange  == 1..(3 * HistoryLimit)
ViewRange == 0..ViewLimit
SeqRange  == 0..HistoryLimit

TxId == [view: ViewRange, seq: SeqRange]

LedgerEntry == [view: ViewRange, tx: IdRange]

\* Total number of entries across every branch, used to bound overall
\* ledger history growth by HistoryLimit.
RECURSIVE LedgerSize(_)
LedgerSize(v2) == IF v2 = <<>> THEN 0 ELSE Len(Head(v2)) + LedgerSize(Tail(v2))

\* The three shapes of external-trace entries.
RwTxRequestEntry  == [type: {RwTxRequest}]
RwTxResponseEntry == [type: {RwTxResponse}, rid: RidRange, tx: TxId, observed: Seq(LedgerEntry)]
StatusEntry       == [type: {TxStatusReceived}, rid: RidRange, tx: TxId, status: Status]

V1Entry == RwTxRequestEntry \cup RwTxResponseEntry \cup StatusEntry

Max(S) == CHOOSE x \in S : \A y \in S : y <= x

\* Independent per-message-type counts, so that HistoryLimit bounds each
\* kind of external-trace growth on its own: submitting new requests never
\* starves already-submitted requests of a response or a status reply.
RequestCount == Cardinality({j \in 1..Len(V1) : V1[j].type = RwTxRequest})
StatusCount  == Cardinality({j \in 1..Len(V1) : V1[j].type = TxStatusReceived})

----------------------------------------------------------------------------
(* Typing *)

LedgerTypeOK == V2 \in Seq(Seq(LedgerEntry))

TypeOK ==
    /\ V1 \in Seq(V1Entry)
    /\ LedgerTypeOK

----------------------------------------------------------------------------
(* Init *)

Init ==
    /\ V1 = <<>>
    /\ V2 = [i \in 1..FirstBranch |-> <<>>]

----------------------------------------------------------------------------
(* Requesting, executing and responding to one read-write transaction *)

\* A request receives a monotonically assigned identifier: its own position
\* in V1.  Requests are never re-issued.
RwTxRequestAction ==
    /\ RequestCount < HistoryLimit
    /\ V1' = Append(V1, [type |-> RwTxRequest])
    /\ UNCHANGED V2

\* Execution appends the request's identifier to the current leader branch,
\* at most once, tagged with that branch's own view.  A later view change
\* can still leave the response referring to this (by then former-leader)
\* branch, since branches are never modified once appended to.
RwTxExecuteAction ==
    \E i \in 1..Len(V1) :
        /\ V1[i].type = RwTxRequest
        /\ ~ \E b \in 1..Len(V2) : \E s \in 1..Len(V2[b]) : V2[b][s].tx = i
        /\ LedgerSize(V2) < HistoryLimit
        /\ LET b == Len(V2) IN
               V2' = [V2 EXCEPT ![b] = Append(@, [view |-> b, tx |-> i])]
    /\ UNCHANGED V1

\* A response reports the ledger prefix observed at the execution position,
\* together with the (view, seq) transaction id.  A request is responded to
\* at most once.
\* Naturally bounded: each request id is responded to at most once, and
\* RwTxRequestAction already caps the number of request ids by HistoryLimit.
RwTxResponseAction ==
    \E i \in 1..Len(V1) :
           /\ V1[i].type = RwTxRequest
           /\ ~ \E k \in 1..Len(V1) : V1[k].type = RwTxResponse /\ V1[k].rid = i
           /\ \E b \in 1..Len(V2) :
                  \E s \in 1..Len(V2[b]) :
                      /\ V2[b][s].tx = i
                      /\ V1' = Append(V1, [type |-> RwTxResponse, rid |-> i,
                                            tx |-> [view |-> V2[b][s].view, seq |-> s],
                                            observed |-> SubSeq(V2[b], 1, s)])
    /\ UNCHANGED V2

\* Unrelated ledger entries advance sequence numbers on the current leader
\* branch without affecting the modelled application history.
AppendOtherTxnAction ==
    /\ LedgerSize(V2) < HistoryLimit
    /\ LET b == Len(V2) IN
           V2' = [V2 EXCEPT ![b] = Append(@, [view |-> b, tx |-> NoTx])]
    /\ UNCHANGED V1

----------------------------------------------------------------------------
(* Status replies *)

\* A committed reply is allowed only if the highest-view branch still shows
\* the same view-tagged transaction at that sequence number, and no
\* incompatible invalidation has already been recorded for it.
StatusCommittedResponseAction ==
    /\ StatusCount < HistoryLimit
    /\ \E j \in 1..Len(V1) :
           /\ V1[j].type = RwTxResponse
           /\ LET i    == V1[j].rid
                  txid == V1[j].tx
                  v    == txid.view
                  s    == txid.seq
                  H    == V2[Len(V2)]
              IN /\ Len(H) >= s
                 /\ H[s] = [view |-> v, tx |-> i]
                 /\ ~ \E k \in 1..Len(V1) :
                          /\ V1[k].type = TxStatusReceived
                          /\ V1[k].rid = i
                          /\ V1[k].status = InvalidStatus
                 /\ V1' = Append(V1, [type |-> TxStatusReceived, rid |-> i,
                                       tx |-> txid, status |-> CommittedStatus])
    /\ UNCHANGED V2

\* An invalid reply may be issued for a response whose transaction has been
\* overwritten at its sequence, bypassed by a higher committed view, or
\* belongs to a future position already ruled out by a higher view seen
\* earlier in the highest branch.  It never contradicts an already-recorded
\* committed reply for the same request.
StatusInvalidResponseAction ==
    \E j \in 1..Len(V1) :
        /\ V1[j].type = RwTxResponse
        /\ LET i    == V1[j].rid
               txid == V1[j].tx
               v    == txid.view
               s    == txid.seq
               H    == V2[Len(V2)]
           IN /\ ~ \E k \in 1..Len(V1) :
                       /\ V1[k].type = TxStatusReceived
                       /\ V1[k].rid = i
                       /\ V1[k].status = CommittedStatus
              /\ \/ (Len(H) >= s /\ H[s] # [view |-> v, tx |-> i])
                 \/ (\E s2 \in 1..Len(H) : s2 <= s /\ H[s2].view > v)
              /\ V1' = Append(V1, [type |-> TxStatusReceived, rid |-> i,
                                    tx |-> txid, status |-> InvalidStatus])
    /\ UNCHANGED V2

MCStatusInvalidResponseAction ==
    /\ StatusCount < HistoryLimit
    /\ StatusInvalidResponseAction

----------------------------------------------------------------------------
(* Leader change: create a new view/branch from a committed prefix of some
   existing branch.  Existing branches are never modified. *)

TruncateLedgerAction ==
    \E b \in 1..Len(V2) :
        LET CommittedTriples ==
                { <<V1[k].tx.view, V1[k].tx.seq, V1[k].rid>> :
                      k \in {m \in 1..Len(V1) : V1[m].type = TxStatusReceived
                                                 /\ V1[m].status = CommittedStatus} }
            RetainAll ==
                \A t \in CommittedTriples :
                    /\ Len(V2[b]) >= t[2]
                    /\ V2[b][t[2]] = [view |-> t[1], tx |-> t[3]]
            MinLen == IF CommittedTriples = {} THEN 0 ELSE Max({t[2] : t \in CommittedTriples})
        IN /\ RetainAll
           /\ \E n \in MinLen..Len(V2[b]) :
                  V2' = Append(V2, SubSeq(V2[b], 1, n))
    /\ UNCHANGED V1

MCTruncateLedgerAction ==
    /\ Len(V2) < ViewLimit
    /\ TruncateLedgerAction

----------------------------------------------------------------------------
(* Bounded multi-node checker action and specification *)

MCNextMultiNodeAction ==
    \/ RwTxRequestAction
    \/ RwTxExecuteAction
    \/ RwTxResponseAction
    \/ StatusCommittedResponseAction
    \/ AppendOtherTxnAction
    \/ MCTruncateLedgerAction
    \/ MCStatusInvalidResponseAction

Next == MCNextMultiNodeAction

Spec == Init /\ [][Next]_vars

MCSpecMultiNode == Init /\ [][MCNextMultiNodeAction]_vars

----------------------------------------------------------------------------
(* Properties *)

\* Every existing branch only ever grows, keeping its prefix immutable.
LedgersMonoProp ==
    [][ \A b \in 1..Len(V2) :
            /\ b \in 1..Len(V2')
            /\ Len(V2'[b]) >= Len(V2[b])
            /\ SubSeq(V2'[b], 1, Len(V2[b])) = V2[b] ]_vars

\* A committed transaction id never later becomes invalid, and vice versa.
CommittedNeverInvalidInv ==
    ~ \E j, k \in 1..Len(V1) :
          /\ V1[j].type = TxStatusReceived /\ V1[k].type = TxStatusReceived
          /\ V1[j].rid = V1[k].rid
          /\ V1[j].status = CommittedStatus /\ V1[k].status = InvalidStatus

\* Committed observations at the same sequence number always agree.
CommittedCompatibleInv ==
    \A j, k \in 1..Len(V1) :
        (/\ V1[j].type = TxStatusReceived /\ V1[j].status = CommittedStatus
         /\ V1[k].type = TxStatusReceived /\ V1[k].status = CommittedStatus
         /\ V1[j].tx.seq = V1[k].tx.seq)
        => (V1[j].tx.view = V1[k].tx.view /\ V1[j].rid = V1[k].rid)

\* A response's reported prefix always matches the (immutable) ledger.
ResponseConsistentWithLedgerInv ==
    \A j \in 1..Len(V1) :
        V1[j].type = RwTxResponse =>
            \E b \in 1..Len(V2) :
                /\ Len(V2[b]) >= V1[j].tx.seq
                /\ V2[b][V1[j].tx.seq] = [view |-> V1[j].tx.view, tx |-> V1[j].rid]
                /\ SubSeq(V2[b], 1, V1[j].tx.seq) = V1[j].observed

============================================================================
