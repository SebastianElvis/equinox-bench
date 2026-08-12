------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences

CONSTANT N

VARIABLES V1, V2, V3

(* O4 is the set of nodes. *)
O4 == 1..N

(* O12 states that the computation is terminated. *)
O12 ==
    /\ \A i \in O4 : ~V1[i]
    /\ \A i \in O4 : V2[i] = 0

Init ==
    /\ V1 \in [O4 -> BOOLEAN]
    /\ V2 = [i \in O4 |-> 0]
    /\ V3 \in BOOLEAN
    /\ (V3 => O12)

(* An active node becomes inactive. Detection can occur in the same step. *)
A4(i) ==
    /\ i \in O4
    /\ V1[i]
    /\ V1' = [V1 EXCEPT ![i] = FALSE]
    /\ V2' = V2
    /\ V3' \in IF O12' THEN {V3, TRUE} ELSE {V3}

(* An active node sends work to a destination node. *)
A3(i, j) ==
    /\ i \in O4
    /\ j \in O4
    /\ V1[i]
    /\ V1' = V1
    /\ V2' = [V2 EXCEPT ![j] = @ + 1]
    /\ V3' = V3

(* A node receives one unit of work and becomes active. *)
A2(i) ==
    /\ i \in O4
    /\ V2[i] > 0
    /\ V1' = [V1 EXCEPT ![i] = TRUE]
    /\ V2' = [V2 EXCEPT ![i] = @ - 1]
    /\ V3' = V3

(* The detector sets the flag only after termination. *)
A1 ==
    /\ O12
    /\ ~V3
    /\ V1' = V1
    /\ V2' = V2
    /\ V3' = TRUE

Next ==
    \/ \E i \in O4 : A4(i)
    \/ \E i \in O4 : \E j \in O4 : A3(i, j)
    \/ \E i \in O4 : A2(i)
    \/ A1

(* O3 explicitly includes a stuttering step. *)
O3 == Next \/ UNCHANGED <<V1, V2, V3>>

Spec ==
    /\ Init
    /\ [][O3]_<<V1, V2, V3>>
    /\ WF_<<V1, V2, V3>>(A1)

(* O11 is the type invariant. *)
O11 ==
    /\ N \in Nat
    /\ V1 \in [O4 -> BOOLEAN]
    /\ V2 \in [O4 -> Nat]
    /\ V3 \in BOOLEAN

(* O10 is only a finite state constraint for TLC. It is not in Spec. *)
O10 == \A i \in O4 : V2[i] <= N

(* O8 is the state safety invariant for detection. *)
O8 == V3 => O12

(* O5 is eventual detection after termination. *)
O5 == O12 ~> V3

(* O2 is the action invariant for the detection flag. *)
O2 == V3 => V3'

(* O1 is a state-level inductive invariant. *)
O1 ==
    /\ O11
    /\ O8

(* O6 states action-level quiescence. *)
O6 == (O12 /\ O3) => O12'

(*
O7 checks a finite Boolean trace. Each element records O12 at one state.
Once a trace reaches termination, all later states stay terminated.
*)
O7(hist) ==
    /\ hist \in Seq(BOOLEAN)
    /\ \A k \in 1..Len(hist) :
          hist[k] => \A m \in k..Len(hist) : hist[m]

(* O9 combines the temporal correctness properties. *)
O9 ==
    /\ []O8
    /\ O5
    /\ [][O2]_V3
    /\ [][O6]_<<V1, V2, V3>>

=============================================================================
