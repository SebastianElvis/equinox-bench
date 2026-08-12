---------------------------- MODULE Solution ----------------------------
(* Asynchronous termination-detection model.
   V1 : activity flag per node
   V2 : pending-message count per node
   V3 : global "termination detected" flag *)

EXTENDS Naturals, Sequences

CONSTANT N

VARIABLES V1, V2, V3

vars == <<V1, V2, V3>>

Nodes == 1..N

TypeOK == /\ V1 \in [Nodes -> BOOLEAN]
          /\ V2 \in [Nodes -> Nat]
          /\ V3 \in BOOLEAN

\* Model-checking-only bound on the (mathematically unbounded) pending
\* counts, so that TLC explores a finite abstraction of the state graph.
StateConstraint == \A n \in Nodes : V2[n] <= 3

\* O4: the underlying computation has actually terminated -
\* every node is inactive and every pending count is zero.
O4 == /\ \A n \in Nodes : ~V1[n]
      /\ \A n \in Nodes : V2[n] = 0

Init == /\ V1 \in [Nodes -> BOOLEAN]
        /\ V2 = [n \in Nodes |-> 0]
        /\ V3 \in BOOLEAN
        /\ V3 => O4

\* A1: the detection flag may be raised only in a terminated state.
A1 == /\ O4
      /\ V3' = TRUE
      /\ V1' = V1
      /\ V2' = V2

\* O12: this step newly reaches termination (was not terminated, now is).
O12 == ~O4 /\ O4'

\* A4(i): active node i becomes inactive; if this newly reaches
\* termination the flag may (but need not) be raised at once.
A4(i) == /\ V1[i]
         /\ V1' = [V1 EXCEPT ![i] = FALSE]
         /\ V2' = V2
         /\ \/ /\ O12
               /\ V3' \in BOOLEAN
            \/ /\ ~O12
               /\ V3' = V3

\* A3(i, j): active node i atomically posts work to any destination j.
A3(i, j) == /\ V1[i]
            /\ V2' = [V2 EXCEPT ![j] = @ + 1]
            /\ V1' = V1
            /\ V3' = V3

\* A2(i): node i receives one pending message, consuming it and
\* becoming active.
A2(i) == /\ V2[i] > 0
         /\ V2' = [V2 EXCEPT ![i] = @ - 1]
         /\ V1' = [V1 EXCEPT ![i] = TRUE]
         /\ V3' = V3

Next == \/ A1
        \/ \E i \in Nodes : A4(i)
        \/ \E i, j \in Nodes : A3(i, j)
        \/ \E i \in Nodes : A2(i)

\* O3: the next-state relation extended with an explicit stutter step.
O3 == Next \/ UNCHANGED vars

Spec == Init /\ [][O3]_vars /\ WF_vars(A1)

-----------------------------------------------------------------------------
(* Properties *)

\* O2: basic type correctness.
O2 == TypeOK

\* O8: soundness - detection is never raised falsely (safety).
O8 == V3 => O4

\* O1: inductive invariant combining well-typedness and soundness.
O1 == O2 /\ O8

\* O5: a terminated state is stable - the underlying computation
\* never resumes once it has stopped.
O5 == O4 => []O4

\* O9: once detection has been signalled, the computation stays
\* terminated forever.
O9 == V3 => []O4

\* O10: completeness - termination is always eventually (in a
\* finite number of steps) detected.
O10 == O4 ~> V3

\* O11: the detection flag, once raised, is never lowered again.
O11 == V3 => []V3

\* O6: action quiescence invariant - once terminated, no data action
\* (only A1, or stuttering) remains enabled.
O6 == O4 => ( /\ \A i \in Nodes : ~ENABLED A2(i)
              /\ \A i \in Nodes : ~ENABLED A4(i)
              /\ \A i, j \in Nodes : ~ENABLED A3(i, j) )

\* O7(hist): trace quiescence invariant - given a finite sequence of
\* recorded states (records with V1, V2 fields), once a terminated
\* state occurs every later state in the sequence is still terminated
\* with identical activity and pending-count components.
O7(hist) ==
  \A k \in 1..Len(hist) :
    (hist[k].V1 = [n \in Nodes |-> FALSE] /\ hist[k].V2 = [n \in Nodes |-> 0])
      => \A m \in k..Len(hist) : /\ hist[m].V1 = hist[k].V1
                                  /\ hist[m].V2 = hist[k].V2

=============================================================================
