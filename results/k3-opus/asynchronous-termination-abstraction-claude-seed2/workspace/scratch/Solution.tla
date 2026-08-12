-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Asynchronous distributed termination detection.                          *)
(*                                                                          *)
(* A set of N nodes exchanges messages asynchronously.  A node is either    *)
(* active or inactive; only an active node may send a message.  A message   *)
(* that has been sent but not yet received is pending at its destination,   *)
(* and receiving a message activates the receiving node.  A computation is  *)
(* terminated iff every node is inactive and no message is pending.         *)
(* The high-level (unimplemented) detection action A1 may set the flag V3   *)
(* only in a terminated state, and the deactivation action A4 may in        *)
(* addition observe that termination has just been reached.                 *)
(***************************************************************************)
EXTENDS Naturals, Sequences

CONSTANT N

ASSUME NIsPosNat == N \in Nat \ {0}

Node == 0 .. N-1

VARIABLES
    V1,     \* V1[n] is TRUE iff node n is currently active
    V2,     \* V2[n] is the number of messages pending at node n
    V3      \* TRUE iff termination has been detected

(* The tuple of all variables. *)
O4 == << V1, V2, V3 >>

(* Quiescence: the computation has terminated. *)
O12 == \A n \in Node : /\ ~ V1[n]
                       /\ V2[n] = 0

(***************************************************************************)
(* Initially, the activity of the nodes is arbitrary, no message is        *)
(* pending, and termination has either not been detected or the initial    *)
(* state is already a terminated one.                                     *)
(***************************************************************************)
Init == /\ V1 \in [Node -> BOOLEAN]
        /\ V2 = [n \in Node |-> 0]
        /\ V3 \in {FALSE, O12}

(***************************************************************************)
(* Node i, which must be active, becomes inactive.  If this step makes the *)
(* computation terminate, termination may (but need not) be detected.      *)
(***************************************************************************)
A4(i) == /\ V1[i]
         /\ V1' = [V1 EXCEPT ![i] = FALSE]
         /\ V2' = V2
         /\ V3' \in {V3, O12'}

(***************************************************************************)
(* The active node i sends a message to node j: one more message is        *)
(* pending at j.                                                          *)
(***************************************************************************)
A3(i, j) == /\ V1[i]
            /\ V2' = [V2 EXCEPT ![j] = @ + 1]
            /\ UNCHANGED << V1, V3 >>

(***************************************************************************)
(* Node i receives a pending message and becomes active.                   *)
(***************************************************************************)
A2(i) == /\ V2[i] > 0
         /\ V2' = [V2 EXCEPT ![i] = @ - 1]
         /\ V1' = [V1 EXCEPT ![i] = TRUE]
         /\ UNCHANGED V3

(***************************************************************************)
(* Termination is detected in a terminated state.                          *)
(***************************************************************************)
A1 == /\ O12
      /\ V3' = TRUE
      /\ UNCHANGED << V1, V2 >>

Next == \/ \E i \in Node : A4(i)
        \/ \E i, j \in Node : A3(i, j)
        \/ \E i \in Node : A2(i)
        \/ A1

(* The next-state relation with explicit stuttering steps. *)
O3 == Next \/ UNCHANGED O4

(***************************************************************************)
(* Only the detection action is required to eventually happen: a           *)
(* terminated computation stays terminated, so A1 remains enabled and weak *)
(* fairness suffices for termination to be detected.  In particular, no    *)
(* node is forced to ever terminate or to receive a pending message.       *)
(***************************************************************************)
Spec == Init /\ [][Next]_O4 /\ WF_O4(A1)

--------------------------------------------------------------------------------
(***************************************************************************)
(*                            Properties                                    *)
(***************************************************************************)

(* Type correctness. *)
O11 == /\ V1 \in [Node -> BOOLEAN]
       /\ V2 \in [Node -> Nat]
       /\ V3 \in BOOLEAN

(* Bound the otherwise infinite state space: used as a TLC constraint.     *)
O10 == \A n \in Node : V2[n] <= 3

(* Main safety property: termination is detected only after termination.   *)
O8 == V3 => O12

(* Detection latches: once termination has been detected the flag stays    *)
(* set forever.                                                            *)
O5 == [](V3 => []V3)

(* Liveness: termination is eventually detected.                           *)
O2 == O12 ~> V3

(* An inductive invariant establishing the safety property O8.             *)
O1 == O11 /\ O8

(* Quiescence as an action property: a terminated computation can never    *)
(* become non-terminated again.                                            *)
O6 == [][O12 => O12']_O4

(* Quiescence as a trace property: in the behaviour prefix hist (a         *)
(* sequence of states, each represented as a record over the variables),   *)
(* no state following a terminated state is non-terminated.                *)
TerminatedIn(s) == \A n \in Node : /\ ~ s.V1[n]
                                   /\ s.V2[n] = 0

O7(hist) == \A i \in DOMAIN hist :
                TerminatedIn(hist[i]) => \A j \in i .. Len(hist) :
                                             TerminatedIn(hist[j])

(* Once termination has been detected, the computation remains terminated  *)
(* forever, i.e. detection is stable and correct.                          *)
O9 == [](V3 => []O12)

--------------------------------------------------------------------------------
THEOREM Spec => []O11
THEOREM Spec => []O8
THEOREM Spec => []O1
THEOREM Spec => O5
THEOREM Spec => O2
THEOREM Spec => O6
THEOREM Spec => O9
================================================================================
