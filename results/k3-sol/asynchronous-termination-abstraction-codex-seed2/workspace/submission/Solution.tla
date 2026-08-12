------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences

CONSTANT N

VARIABLES V1, V2, V3

ASSUME N \in Nat \ {0}

\* O4 is the set of nodes.
O4 == 1..N

\* O5 states that the computation has terminated.
O5 ==
  /\ \A i \in O4 : ~V1[i]
  /\ \A i \in O4 : V2[i] = 0

\* O12 is the tuple of all variables.
O12 == <<V1, V2, V3>>

Init ==
  /\ V1 \in [O4 -> BOOLEAN]
  /\ V2 = [i \in O4 |-> 0]
  /\ V3 \in {FALSE, O5}

\* An active node becomes inactive. The step can also detect termination.
A4(i) ==
  /\ i \in O4
  /\ V1[i]
  /\ LET NewV1 == [V1 EXCEPT ![i] = FALSE]
         NewTerminated ==
           /\ \A k \in O4 : ~NewV1[k]
           /\ \A k \in O4 : V2[k] = 0
     IN /\ V1' = NewV1
        /\ UNCHANGED V2
        /\ V3' \in {V3, V3 \/ NewTerminated}

\* An active node sends one unit of work to any node.
A3(i, j) ==
  /\ i \in O4
  /\ j \in O4
  /\ V1[i]
  /\ V2' = [V2 EXCEPT ![j] = @ + 1]
  /\ UNCHANGED <<V1, V3>>

\* A node receives one unit of work and becomes active.
A2(i) ==
  /\ i \in O4
  /\ V2[i] > 0
  /\ V1' = [V1 EXCEPT ![i] = TRUE]
  /\ V2' = [V2 EXCEPT ![i] = @ - 1]
  /\ UNCHANGED V3

\* The detector sets the flag only after termination.
A1 ==
  /\ O5
  /\ V3' = TRUE
  /\ UNCHANGED <<V1, V2>>

Next ==
  \/ A1
  \/ \E i \in O4 : A4(i)
  \/ \E i \in O4 : A2(i)
  \/ \E i \in O4 : \E j \in O4 : A3(i, j)

\* O3 explicitly includes a stuttering step.
O3 == Next \/ UNCHANGED O12

Spec ==
  /\ Init
  /\ [][Next]_O12
  /\ WF_O12(A1)

\* O11 is the type invariant.
O11 ==
  /\ V1 \in [O4 -> BOOLEAN]
  /\ V2 \in [O4 -> Nat]
  /\ V3 \in BOOLEAN

\* O10 gives TLC a finite state space. It is not part of Spec.
O10 == V2 \in [O4 -> 0..N]

\* O2 states that detection is sound.
O2 == V3 => O5

\* O1 is the inductive state invariant.
O1 == O11 /\ O2

\* O6 is the action form of the quiescence invariant.
\* The detector can change V3, but no step can change work after termination.
O6 ==
  (O5 /\ O3) =>
    /\ O5'
    /\ UNCHANGED <<V1, V2>>

\* A snapshot is the tuple <<activity, pending counts, detection flag>>.
TerminatedSnapshot(snapshot) ==
  /\ DOMAIN snapshot = 1..3
  /\ snapshot[1] \in [O4 -> BOOLEAN]
  /\ snapshot[2] \in [O4 -> Nat]
  /\ snapshot[3] \in BOOLEAN
  /\ \A i \in O4 : ~snapshot[1][i]
  /\ \A i \in O4 : snapshot[2][i] = 0

\* O7 is the finite-trace form of the quiescence invariant.
O7(hist) ==
  \A k \in 1..(Len(hist) - 1) :
    TerminatedSnapshot(hist[k]) =>
      /\ TerminatedSnapshot(hist[k + 1])
      /\ hist[k + 1][1] = hist[k][1]
      /\ hist[k + 1][2] = hist[k][2]
      /\ (hist[k][3] => hist[k + 1][3])

\* O8 is the detection safety property.
O8 == []O2

\* O9 is eventual detection. Weak fairness of A1 proves this property.
O9 == O5 ~> V3

=============================================================================
