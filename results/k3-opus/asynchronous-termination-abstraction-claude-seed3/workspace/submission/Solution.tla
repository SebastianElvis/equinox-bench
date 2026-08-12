------------------------------- MODULE Solution -------------------------------
(***************************************************************************)
(* Asynchronous distributed termination detection.                         *)
(*                                                                         *)
(* N nodes exchange messages asynchronously.  A node is either active or    *)
(* inactive; every node has a count of messages that have been sent to it   *)
(* but not yet received.  An active node may send a message to any node     *)
(* (atomically bumping the destination's pending count); receiving a        *)
(* message removes one pending message and makes the receiver active.  An   *)
(* active node may become inactive at any time.  The computation as a whole *)
(* is terminated when no node is active and no message is in flight.  A     *)
(* (here unspecified) detection algorithm may raise the detection flag; it  *)
(* is only allowed to do so in a terminated state.                         *)
(***************************************************************************)
EXTENDS Naturals, Sequences, FiniteSets

CONSTANT N

ASSUME NAssumption == N \in Nat \ {0}

(***************************************************************************)
(* The set of nodes.                                                       *)
(***************************************************************************)
O4 == 0 .. N-1

VARIABLES
    V1,  \* V1[n] is TRUE iff node n is active
    V2,  \* V2[n] is the number of messages in flight towards node n
    V3   \* TRUE iff termination has been detected

(***************************************************************************)
(* The tuple of all variables.                                             *)
(***************************************************************************)
O12 == << V1, V2, V3 >>

(***************************************************************************)
(* A computation is terminated iff every node is inactive and no message   *)
(* is pending.                                                             *)
(***************************************************************************)
O11 == \A n \in O4 : /\ ~ V1[n]
                     /\ V2[n] = 0

(***************************************************************************)
(* Type correctness.                                                       *)
(***************************************************************************)
O8 == /\ V1 \in [O4 -> BOOLEAN]
      /\ V2 \in [O4 -> Nat]
      /\ V3 \in BOOLEAN

-------------------------------------------------------------------------------
(***************************************************************************)
(* Initially, the activation status of the nodes is arbitrary, no message  *)
(* is in flight, and termination has not been detected -- unless the       *)
(* computation happens to be terminated already, in which case detection   *)
(* may (but need not) hold from the very beginning.                        *)
(***************************************************************************)
Init ==
    /\ V1 \in [O4 -> BOOLEAN]
    /\ V2 = [n \in O4 |-> 0]
    /\ V3 \in {FALSE, O11}

(***************************************************************************)
(* Node i, which must be active, becomes inactive.  If the computation is  *)
(* terminated by this very step, termination may be detected.              *)
(***************************************************************************)
A4(i) ==
    /\ V1[i]
    /\ V1' = [V1 EXCEPT ![i] = FALSE]
    /\ V2' = V2
    /\ V3' \in {V3, O11'}

(***************************************************************************)
(* Active node i sends a message to node j: the number of messages pending *)
(* at j is incremented.  Sending is asynchronous, so nothing else changes. *)
(***************************************************************************)
A3(i, j) ==
    /\ V1[i]
    /\ V2' = [V2 EXCEPT ![j] = @ + 1]
    /\ UNCHANGED << V1, V3 >>

(***************************************************************************)
(* Node i receives a pending message: the message is consumed and i        *)
(* becomes active.                                                         *)
(***************************************************************************)
A2(i) ==
    /\ V2[i] > 0
    /\ V2' = [V2 EXCEPT ![i] = @ - 1]
    /\ V1' = [V1 EXCEPT ![i] = TRUE]
    /\ UNCHANGED V3

(***************************************************************************)
(* Termination is detected.  This is only allowed in a terminated state.   *)
(***************************************************************************)
A1 ==
    /\ O11
    /\ V3' = TRUE
    /\ UNCHANGED << V1, V2 >>

Next ==
    \/ \E i \in O4 : A4(i)
    \/ \E i \in O4 : A2(i)
    \/ \E i, j \in O4 : A3(i, j)
    \/ A1

(***************************************************************************)
(* The next-state relation with stuttering steps made explicit.            *)
(***************************************************************************)
O3 == Next \/ UNCHANGED O12

(***************************************************************************)
(* Termination has to be detected eventually, hence weak fairness of the   *)
(* detection action.  No fairness is required of the computation itself.   *)
(***************************************************************************)
Spec == Init /\ [][Next]_O12 /\ WF_O12(A1)

-------------------------------------------------------------------------------
(***************************************************************************)
(* Safety: termination is only ever detected when the computation really   *)
(* is terminated.                                                          *)
(***************************************************************************)
O5 == V3 => O11

(***************************************************************************)
(* An inductive invariant establishing the safety property above.          *)
(***************************************************************************)
O1 == /\ O8
      /\ V3 => O11

(***************************************************************************)
(* Once detected, termination holds forever after.                         *)
(***************************************************************************)
O2 == [](V3 => []O11)

(***************************************************************************)
(* Quiescence as an action invariant: a terminated computation cannot be   *)
(* resurrected by any step.                                                *)
(***************************************************************************)
O6 == [][O11 => O11']_O12

(***************************************************************************)
(* Quiescence as a trace invariant: in any prefix of a behavior, once a    *)
(* state is terminated, so is every later state.  hist is the sequence of  *)
(* states of the trace, each state being a record with the fields V1, V2   *)
(* and V3.                                                                 *)
(***************************************************************************)
O7(hist) ==
    \A k \in DOMAIN hist :
        (\A n \in O4 : ~ hist[k].V1[n] /\ hist[k].V2[n] = 0)
            => \A m \in k .. Len(hist) :
                   \A n \in O4 : ~ hist[m].V1[n] /\ hist[m].V2[n] = 0

(***************************************************************************)
(* Liveness: termination is eventually detected.                           *)
(***************************************************************************)
O9 == [](O11 => <> V3)

(***************************************************************************)
(* A state constraint bounding the number of in-flight messages, which     *)
(* makes the state space finite.                                           *)
(***************************************************************************)
O10 == \A n \in O4 : V2[n] <= 3

-------------------------------------------------------------------------------
THEOREM Spec => []O5
THEOREM Spec => O2
THEOREM Spec => O6
THEOREM Spec => O9
===============================================================================
