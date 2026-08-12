-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Asynchronous distributed computation with termination detection.        *)
(*                                                                         *)
(* N nodes exchange messages asynchronously.  V1[i] records whether node   *)
(* i is active, V2[i] counts the messages that are in flight towards node  *)
(* i, and V3 records whether termination has been detected.  A             *)
(* computation is terminated (O12) when no node is active and no message   *)
(* is pending anywhere.                                                    *)
(***************************************************************************)
EXTENDS Naturals, Sequences

CONSTANT N                    \* number of nodes

ASSUME NAssumption == N \in Nat \ {0}

VARIABLES
    V1,                       \* V1[i]: is node i active?
    V2,                       \* V2[i]: number of messages pending at node i
    V3                        \* has termination been detected?

vars == << V1, V2, V3 >>

O4 == 0 .. N-1                \* the set of nodes

(***************************************************************************)
(* The computation has terminated iff every node is inactive and no        *)
(* message is in flight.                                                   *)
(***************************************************************************)
O12 == \A n \in O4 : ~ V1[n] /\ V2[n] = 0

(***************************************************************************)
(* Type correctness.                                                       *)
(***************************************************************************)
O11 ==
    /\ V1 \in [O4 -> BOOLEAN]
    /\ V2 \in [O4 -> Nat]
    /\ V3 \in BOOLEAN

--------------------------------------------------------------------------------
(***************************************************************************)
(* Initial condition: the activation status of the nodes is arbitrary, no  *)
(* message is pending, and termination has not been detected -- unless the *)
(* computation has already terminated, in which case detection may hold.   *)
(***************************************************************************)
Init ==
    /\ V1 \in [O4 -> BOOLEAN]
    /\ V2 = [n \in O4 |-> 0]
    /\ V3 \in {FALSE, O12}

(***************************************************************************)
(* An active node may become inactive.  Doing so may bring the whole       *)
(* computation to termination, and in that case the node is allowed to     *)
(* detect the freshly reached termination.                                 *)
(***************************************************************************)
A4(i) ==
    /\ V1[i]
    /\ V1' = [V1 EXCEPT ![i] = FALSE]
    /\ V2' = V2
    /\ V3' \in {V3, O12'}

(***************************************************************************)
(* An active node i sends a message to node j: the count of messages       *)
(* pending at j is incremented atomically.                                 *)
(***************************************************************************)
A3(i, j) ==
    /\ V1[i]
    /\ V2' = [V2 EXCEPT ![j] = @ + 1]
    /\ UNCHANGED << V1, V3 >>

(***************************************************************************)
(* Node i receives a pending message: the message is consumed and the      *)
(* receiver becomes active.                                                *)
(***************************************************************************)
A2(i) ==
    /\ V2[i] > 0
    /\ V2' = [V2 EXCEPT ![i] = @ - 1]
    /\ V1' = [V1 EXCEPT ![i] = TRUE]
    /\ UNCHANGED V3

(***************************************************************************)
(* Termination may be detected, but only in a terminated state.            *)
(***************************************************************************)
A1 ==
    /\ O12
    /\ V3' = TRUE
    /\ UNCHANGED << V1, V2 >>

Next ==
    \/ \E i \in O4 : A4(i)
    \/ \E i, j \in O4 : A3(i, j)
    \/ \E i \in O4 : A2(i)
    \/ A1

(***************************************************************************)
(* The next-state relation with stuttering steps made explicit.            *)
(***************************************************************************)
O3 == Next \/ UNCHANGED vars

(***************************************************************************)
(* Only the detection of termination is required to eventually happen.     *)
(***************************************************************************)
Spec == Init /\ [][Next]_vars /\ WF_vars(A1)

--------------------------------------------------------------------------------
(***************************************************************************)
(*                              Properties                                 *)
(***************************************************************************)

(***************************************************************************)
(* Inductive invariant: type correctness together with the fact that       *)
(* detection only ever holds in a terminated state.                        *)
(***************************************************************************)
O1 == O11 /\ (V3 => O12)

(***************************************************************************)
(* Termination is eventually detected.                                     *)
(***************************************************************************)
O2 == O12 ~> V3

(***************************************************************************)
(* Safety, as a state invariant: no false detection.                       *)
(***************************************************************************)
O5 == V3 => O12

(***************************************************************************)
(* Quiescence as an action property: a terminated computation stays        *)
(* terminated.                                                             *)
(***************************************************************************)
O6 == [][O12 => O12']_vars

(***************************************************************************)
(* Quiescence over a finite history hist of states, each of which is a     *)
(* record [V1 |-> ..., V2 |-> ..., V3 |-> ...] (a tuple << V1, V2, V3 >>   *)
(* is accepted as well): once terminated, always terminated.               *)
(***************************************************************************)
TerminatedAt(s) ==
    LET a == IF DOMAIN s = 1 .. 3 THEN s[1] ELSE s.V1
        p == IF DOMAIN s = 1 .. 3 THEN s[2] ELSE s.V2
    IN  \A n \in O4 : ~ a[n] /\ p[n] = 0

O7(hist) ==
    \A i \in 1 .. (Len(hist) - 1) :
        TerminatedAt(hist[i]) => TerminatedAt(hist[i+1])

(***************************************************************************)
(* Safety: termination is detected only when the computation has really    *)
(* terminated.                                                             *)
(***************************************************************************)
O8 == [](V3 => O12)

(***************************************************************************)
(* Stability: once termination has been detected, detection persists.      *)
(***************************************************************************)
O9 == [](V3 => []V3)

(***************************************************************************)
(* A state constraint bounding the number of pending messages, so that     *)
(* TLC explores a finite state space.                                      *)
(***************************************************************************)
O10 == \A n \in O4 : V2[n] <= 3

THEOREM Spec => O8 /\ O2
================================================================================
