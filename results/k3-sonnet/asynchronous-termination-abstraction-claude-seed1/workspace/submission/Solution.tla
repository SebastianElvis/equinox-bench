---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* Asynchronous termination detection for N nodes.                        *)
(*                                                                         *)
(*  V1 : [Nodes -> BOOLEAN]  -- V1[n] is TRUE iff node n is active         *)
(*  V2 : [Nodes -> Nat]      -- V2[n] is the number of pending messages    *)
(*                              addressed to node n                        *)
(*  V3 : BOOLEAN             -- has termination been detected              *)
(*  hist : BOOLEAN           -- auxiliary latch: has the computation ever  *)
(*                              been observed terminated so far            *)
(***************************************************************************)
EXTENDS Naturals

CONSTANT N

VARIABLES V1, V2, V3, hist

vars == <<V1, V2, V3, hist>>

Nodes == 1..N

----------------------------------------------------------------------------
(* Basic definitions *)

\* O4: the computation has terminated -- every node inactive, no messages pending
O4 == \A n \in Nodes : (~V1[n]) /\ (V2[n] = 0)

\* O12: type correctness invariant
O12 ==
  /\ V1 \in [Nodes -> BOOLEAN]
  /\ V2 \in [Nodes -> Nat]
  /\ V3 \in BOOLEAN
  /\ hist \in BOOLEAN

----------------------------------------------------------------------------
(* Initialisation *)

Init ==
  /\ V1 \in [Nodes -> BOOLEAN]
  /\ V2 = [n \in Nodes |-> 0]
  /\ V3 \in BOOLEAN
  /\ (V3 => O4)
  /\ hist = O4

----------------------------------------------------------------------------
(* Transitions *)

\* A3(i, j): active node i sends work to j, incrementing j's pending count.
A3(i, j) ==
  /\ V1[i]
  /\ V2' = [V2 EXCEPT ![j] = @ + 1]
  /\ V1' = V1
  /\ V3' = V3
  /\ hist' = (hist \/ O4')

\* A2(i): node i receives a pending message, decrementing its count and activating it.
A2(i) ==
  /\ V2[i] > 0
  /\ V2' = [V2 EXCEPT ![i] = @ - 1]
  /\ V1' = [V1 EXCEPT ![i] = TRUE]
  /\ V3' = V3
  /\ hist' = (hist \/ O4')

\* A4(i): active node i deactivates, possibly detecting newly reached termination.
A4(i) ==
  /\ V1[i]
  /\ V1' = [V1 EXCEPT ![i] = FALSE]
  /\ V2' = V2
  /\ V3' \in {V3, TRUE}
  /\ (V3' # V3) => O4'
  /\ hist' = (hist \/ O4')

\* A1: the detection flag may only be raised once the computation has terminated.
A1 ==
  /\ O4
  /\ V3' = TRUE
  /\ V1' = V1
  /\ V2' = V2
  /\ hist' = (hist \/ O4')

Next ==
  \/ \E i \in Nodes : A2(i)
  \/ \E i, j \in Nodes : A3(i, j)
  \/ \E i \in Nodes : A4(i)
  \/ A1

\* O3: Next, with stuttering explicitly permitted.
O3 == Next \/ UNCHANGED vars

Spec == Init /\ [][O3]_vars /\ WF_vars(A1)

----------------------------------------------------------------------------
(* Properties *)

\* O1: inductive invariant -- types are respected and detection is sound.
O1 == O12 /\ (V3 => O4)

\* O10: pending counts stay finite/bounded -- keeps the reachable state space finite.
O10 == \A n \in Nodes : V2[n] <= N

\* O6: action quiescence -- once terminated, no node can send, receive, or deactivate.
O6 ==
  O4 =>
    /\ \A i \in Nodes : ~ENABLED A2(i)
    /\ \A i, j \in Nodes : ~ENABLED A3(i, j)
    /\ \A i \in Nodes : ~ENABLED A4(i)

\* O7(hist): trace quiescence -- if termination was ever observed, it still holds now.
O7(h) == h => O4

\* Zero-argument instance of O7 used by TLC.
O7Trace == O7(hist)

\* O2: safety -- the flag is never raised unless the computation has actually terminated.
O2 == [](V3 => O4)

\* O5: safety -- termination, once reached, is never left (no un-termination).
O5 == [][O4 => O4']_vars

\* O8: safety -- the inductive invariant holds in every reachable state.
O8 == [](O1)

\* O9: liveness -- a computation that terminates is eventually detected.
O9 == O4 ~> V3

\* O11: liveness -- a computation that terminates is eventually, and permanently, detected.
O11 == O4 ~> []V3

============================================================================
