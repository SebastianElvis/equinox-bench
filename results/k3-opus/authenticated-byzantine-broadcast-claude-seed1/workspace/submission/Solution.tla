--------------------------------- MODULE Solution ---------------------------------
(***************************************************************************)
(* One round of asynchronous authenticated reliable broadcast (echo        *)
(* broadcast) among the processes 1..N, of which at most T may be          *)
(* Byzantine and exactly F are faulty in an initial state.                 *)
(*                                                                        *)
(* The broadcaster is not modelled: every process starts in a local state  *)
(* that records whether it received the broadcaster's initial value        *)
(* ("V1") or not ("V0").  A correct process that echoes moves to "SE" and  *)
(* a correct process that accepts moves to "AC".                          *)
(*                                                                        *)
(* Observable interface:                                                  *)
(*   V1 -- the (immutable) set of correct processes                        *)
(*   V2 -- the (immutable) set of faulty processes                        *)
(*   V3 -- the local state of every process                               *)
(*   V4 -- the authenticated echo messages received by every process      *)
(*   V5 -- the echo messages sent by the correct processes                *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS N,                  \* the number of processes
          T,                  \* the maximal number of Byzantine processes
          F                   \* the number of faulty processes

VARIABLES V1,                 \* the set of correct processes
          V2,                 \* the set of faulty processes
          V3,                 \* V3[i] is the local state of process i
          V4,                 \* V4[i] are the echoes received by process i
          V5                  \* the echoes sent by the correct processes

ASSUME N > 3 * T /\ T >= F /\ F >= 0

O1 == 1 .. N                            \* all processes, correct and faulty
O4 == { "V0", "V1", "SE", "AC" }        \* the possible local states
O5 == { "ECHO" }                        \* the message types of this round
O7 == << V1, V2, V3, V4, V5 >>          \* all variables of the specification

(* An authenticated echo carries the identity of its sender.  A faulty       *)
(* identity can only sign echoes on its own behalf, so these are all the     *)
(* messages the faulty processes are able to contribute.                     *)
O8 == V2 \X O5

(***************************************************************************)
(* Initial states.  The processes are partitioned into correct and faulty   *)
(* ones, exactly F of them being faulty, no echo has been sent or received  *)
(* and the initial-receipt state is chosen independently for each process.   *)
(***************************************************************************)
Init ==
  /\ V2 \in SUBSET O1
  /\ Cardinality(V2) = F
  /\ V1 = O1 \ V2
  /\ V3 \in [ O1 -> { "V0", "V1" } ]
  /\ V4 = [ i \in O1 |-> {} ]
  /\ V5 = {}

(* The restricted initialization: no process received the initial value.    *)
O6 ==
  /\ V2 \in SUBSET O1
  /\ Cardinality(V2) = F
  /\ V1 = O1 \ V2
  /\ V3 = [ i \in O1 |-> "V0" ]
  /\ V4 = [ i \in O1 |-> {} ]
  /\ V5 = {}

(***************************************************************************)
(* Receiving messages.  The process self nondeterministically enlarges its  *)
(* set of received echoes with echoes that were already sent by correct     *)
(* processes and, when includeByz is TRUE, with echoes forged by the faulty *)
(* identities on their own behalf.  Received messages are never lost.       *)
(***************************************************************************)
O9(self, includeByz) ==
  \E msgs \in SUBSET (IF includeByz THEN V5 \cup O8 ELSE V5) :
      V4' = [ V4 EXCEPT ![self] = V4[self] \cup msgs ]

(***************************************************************************)
(* The local reactions of a correct process.  Each of them inspects the set *)
(* of messages received after the receive step, that is, V4'[self].         *)
(***************************************************************************)

(* A process that received the initial value and has not echoed yet echoes. *)
O17(self) ==
  /\ V3[self] = "V1"
  /\ V3' = [ V3 EXCEPT ![self] = "SE" ]
  /\ V5' = V5 \cup { << self, "ECHO" >> }

(* Enough echoes to relay, but not enough to accept: echo.                 *)
O18(self) ==
  /\ V3[self] /= "SE"
  /\ V3[self] /= "AC"
  /\ Cardinality(V4'[self]) >= N - 2 * T
  /\ Cardinality(V4'[self]) < N - T
  /\ V3' = [ V3 EXCEPT ![self] = "SE" ]
  /\ V5' = V5 \cup { << self, "ECHO" >> }

(* Enough echoes to accept, without having echoed before: echo and accept. *)
O19(self) ==
  /\ V3[self] /= "SE"
  /\ V3[self] /= "AC"
  /\ Cardinality(V4'[self]) >= N - T
  /\ V3' = [ V3 EXCEPT ![self] = "AC" ]
  /\ V5' = V5 \cup { << self, "ECHO" >> }

(* Enough echoes to accept after having echoed: accept, send nothing.      *)
O20(self) ==
  /\ V3[self] = "SE"
  /\ Cardinality(V4'[self]) >= N - T
  /\ V3' = [ V3 EXCEPT ![self] = "AC" ]
  /\ V5' = V5

(* Exactly one applicable local reaction of the correct process self.      *)
O11(self) ==
  \/ O17(self)
  \/ O18(self)
  \/ O19(self)
  \/ O20(self)

(* A step of the correct process self: receive, then react.                *)
A1(self) ==
  /\ O9(self, TRUE)
  /\ O11(self)
  /\ UNCHANGED << V1, V2 >>

(* The same step, but receiving only echoes of correct senders.  This is    *)
(* the step whose aggregate is required to be weakly fair.                  *)
O10(self) ==
  /\ O9(self, FALSE)
  /\ O11(self)
  /\ UNCHANGED << V1, V2 >>

Next == \/ \E self \in V1 : A1(self)
        \/ UNCHANGED O7

Spec == Init /\ [][Next]_O7 /\ WF_O7(\E self \in V1 : O10(self))

(* The behaviour used for the unforgeability argument needs no fairness.    *)
O13 == O6 /\ [][Next]_O7

(***************************************************************************)
(* The state domains.                                                      *)
(***************************************************************************)
O14 ==
  /\ V1 \subseteq O1
  /\ V2 \subseteq O1
  /\ V3 \in [ O1 -> O4 ]
  /\ V4 \in [ O1 -> SUBSET (O1 \X O5) ]
  /\ V5 \in SUBSET (V1 \X O5)

(***************************************************************************)
(* The correct and the faulty processes partition the processes, and there  *)
(* are exactly F faulty ones.                                              *)
(***************************************************************************)
O3 ==
  /\ V1 \cup V2 = O1
  /\ V1 \cap V2 = {}
  /\ Cardinality(V2) = F
  /\ Cardinality(V1) = N - F

(***************************************************************************)
(* Correctness: if all correct processes received the initial value, then   *)
(* eventually all correct processes accept.                                *)
(***************************************************************************)
O2 == (\A i \in V1 : V3[i] = "V1") => <>(\A i \in V1 : V3[i] = "AC")

(***************************************************************************)
(* Relay: once a correct process accepts, eventually all correct processes  *)
(* accept.                                                                 *)
(***************************************************************************)
O12 == [] ( (\E i \in V1 : V3[i] = "AC") => <>(\A i \in V1 : V3[i] = "AC") )

(***************************************************************************)
(* Unforgeability: no correct process accepts.  It is an invariant of the   *)
(* behaviours in which no correct process received the initial value.       *)
(***************************************************************************)
O16 == \A i \in V1 : V3[i] /= "AC"

O15 == (\A i \in V1 : V3[i] = "V0") => [] O16

===================================================================================
