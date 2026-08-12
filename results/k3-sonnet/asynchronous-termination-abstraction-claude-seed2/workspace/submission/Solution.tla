---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* A diffusing-computation style termination-detection algorithm.  N nodes *)
(* communicate asynchronously; V1 records which nodes are active, V2       *)
(* records, per node, the number of messages pending delivery to it, and   *)
(* V3 is a global flag that a monitor may raise once it observes that the  *)
(* computation is quiescent (no active node, no pending message).          *)
(***************************************************************************)
EXTENDS Naturals, Sequences

CONSTANT N

ASSUME N \in Nat

Node == 1..N

VARIABLES V1, V2, V3

vars == <<V1, V2, V3>>

TypeOK == /\ V1 \in [Node -> BOOLEAN]
          /\ V2 \in [Node -> Nat]
          /\ V3 \in BOOLEAN

(* The computation has become quiescent: nothing is active and nothing is *)
(* in flight.  This is the condition termination detection must discover. *)
Terminated == /\ \A n \in Node : ~V1[n]
              /\ \A n \in Node : V2[n] = 0

O4  == Terminated
O12 == TypeOK

-----------------------------------------------------------------------------
Init == /\ V1 \in [Node -> BOOLEAN]
        /\ V2 = [n \in Node |-> 0]
        /\ V3 \in BOOLEAN
        /\ V3 => O4

(* A1: the detector may raise the flag, but only once the computation is  *)
(* actually quiescent.                                                    *)
A1 == /\ O4
      /\ ~V3
      /\ V3' = TRUE
      /\ UNCHANGED <<V1, V2>>

(* A2(i): node i receives one pending message, consuming it and becoming  *)
(* active.                                                                *)
A2(i) == /\ V2[i] > 0
         /\ V2' = [V2 EXCEPT ![i] = @ - 1]
         /\ V1' = [V1 EXCEPT ![i] = TRUE]
         /\ UNCHANGED V3

(* A3(i,j): active node i sends a message to j, atomically incrementing   *)
(* j's pending count.                                                     *)
A3(i, j) == /\ V1[i]
            /\ V2' = [V2 EXCEPT ![j] = @ + 1]
            /\ UNCHANGED <<V1, V3>>

(* A4(i): active node i deactivates.  If that action happens to make the  *)
(* computation quiescent, the deactivating step may itself (optionally)   *)
(* raise the flag; it need not, since A1 is the action fairness relies on *)
(* to guarantee eventual detection.                                       *)
A4(i) == /\ V1[i]
         /\ V1' = [V1 EXCEPT ![i] = FALSE]
         /\ UNCHANGED V2
         /\ LET TerminatedAfter == (\A m \in Node : ~V1'[m]) /\ (\A m \in Node : V2[m] = 0)
            IN  V3' \in (IF TerminatedAfter THEN {V3, TRUE} ELSE {V3})

Next == \/ A1
        \/ \E i \in Node : A4(i)
        \/ \E i, j \in Node : A3(i, j)
        \/ \E i \in Node : A2(i)

O3 == Next \/ UNCHANGED vars

Spec == Init /\ [][O3]_vars /\ WF_vars(A1)

-----------------------------------------------------------------------------
(* Properties *)

(* O1: the inductive invariant carried by the algorithm - the state is    *)
(* well typed, and the flag never lies: whenever it is raised the         *)
(* computation really is quiescent.                                       *)
O1 == O12 /\ (V3 => O4)

(* O8: safety - the inductive invariant holds throughout every behavior.  *)
O8 == [](O1)

(* O2: once raised the flag is never lowered again.                      *)
O2 == [](V3 => [](V3))

(* O5: liveness - once the computation is quiescent, detection eventually *)
(* happens (this needs the fairness assumption on A1).                    *)
O5 == O4 ~> V3

(* O9: liveness - once the computation is quiescent, detection eventually *)
(* happens and, by O2, remains permanently raised.                        *)
O9 == O4 ~> [](V3)

(* O10: pending counts are always well-defined natural numbers - the      *)
(* "finite" quantities the state section promises.                        *)
O10 == \A n \in Node : V2[n] \in Nat

(* O11: the algorithm's overall correctness theorem, combining safety and *)
(* liveness.                                                               *)
O11 == O8 /\ O5

(* O6: action-level quiescence invariant - once quiescent, no work action *)
(* remains enabled; only the detector A1 (or stuttering) may still occur. *)
O6 == O4 => /\ \A i \in Node : ~ENABLED A2(i)
            /\ \A i \in Node : ~ENABLED A4(i)
            /\ \A i, j \in Node : ~ENABLED A3(i, j)

(* O7(hist): trace-level quiescence invariant.  Given a finite history of *)
(* state snapshots (records with fields V1 and V2), quiescence, once      *)
(* observed in the trace, persists at every later recorded snapshot.      *)
QuiescentSnap(s) == (\A n \in Node : ~s.V1[n]) /\ (\A n \in Node : s.V2[n] = 0)

O7(hist) == \A k \in 1..(Len(hist) - 1) :
              QuiescentSnap(hist[k]) => QuiescentSnap(hist[k + 1])

-----------------------------------------------------------------------------
(* Bounds the otherwise-unbounded pending counts so that TLC explores a   *)
(* finite state space; it is not part of the mathematical spec itself.    *)
StateConstraint == \A n \in Node : V2[n] <= N

=============================================================================
