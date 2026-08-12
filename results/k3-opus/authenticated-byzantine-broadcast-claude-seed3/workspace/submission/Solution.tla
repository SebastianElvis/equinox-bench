--------------------------- MODULE Solution ---------------------------
(***************************************************************************)
(* One round of asynchronous authenticated reliable broadcast among the    *)
(* processes 1 .. N.  At most T of them may be Byzantine, exactly F are    *)
(* selected as faulty in an initial state.  The broadcaster itself is not  *)
(* modelled: every process starts in a local state that tells whether it   *)
(* received the initial value of the broadcaster ("V1") or not ("V0").     *)
(*                                                                         *)
(*   V1 : pc      -- the local state of every process                      *)
(*   V2 : rcvd    -- the authenticated echoes received by every process    *)
(*   V3 : sent    -- the echoes sent by the correct processes              *)
(*   V4 : Corr    -- the correct processes                                 *)
(*   V5 : Faulty  -- the faulty (Byzantine) processes                      *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS N,    \* the number of processes
          T,    \* an upper bound on the number of Byzantine processes
          F     \* the number of Byzantine processes in a behaviour

VARIABLES V1, V2, V3, V4, V5

ASSUME /\ N \in Nat /\ T \in Nat /\ F \in Nat
       /\ N > 3 * T
       /\ T >= F
       /\ F >= 0

(***************************************************************************)
(* Static sets.                                                            *)
(***************************************************************************)
O1 == 1 .. N                            \* all the processes

O4 == { "V0", "V1", "SE", "AC" }        \* the local states:
                                        \*   V0 : did not receive the value
                                        \*   V1 : received the value
                                        \*   SE : echoed, not accepted
                                        \*   AC : accepted

O5 == { "ECHO" }                        \* the message kinds

O7 == << V1, V2, V3, V4, V5 >>          \* the tuple of all the variables

(* the echoes a faulty identity may produce: only under its own identity *)
O8 == V5 \X O5

(***************************************************************************)
(* Initial states.                                                         *)
(***************************************************************************)
Init ==
  /\ V5 \in { S \in SUBSET O1 : Cardinality(S) = F }
  /\ V4 = O1 \ V5
  /\ V1 \in [ O1 -> {"V0", "V1"} ]
  /\ V2 = [ i \in O1 |-> {} ]
  /\ V3 = {}

(* the restricted initialization: nobody received the initial value *)
O6 ==
  /\ V5 \in { S \in SUBSET O1 : Cardinality(S) = F }
  /\ V4 = O1 \ V5
  /\ V1 = [ i \in O1 |-> "V0" ]
  /\ V2 = [ i \in O1 |-> {} ]
  /\ V3 = {}

(***************************************************************************)
(* Receiving messages.  A correct process enlarges its set of received     *)
(* messages by an arbitrary subset of the echoes sent by correct processes *)
(* and, when includeByz is TRUE, by an arbitrary subset of the echoes the  *)
(* faulty identities may forge on their own behalf.  Received messages are *)
(* never lost.                                                             *)
(***************************************************************************)
O9(self, includeByz) ==
  \E msgs \in SUBSET (V3 \cup (IF includeByz THEN O8 ELSE {})) :
     V2' = [ V2 EXCEPT ![self] = V2[self] \cup msgs ]

(***************************************************************************)
(* The local reactions of a correct process.  They are evaluated after the *)
(* receive step, hence the guards refer to V2'.                            *)
(***************************************************************************)

(* the process received the value from the broadcaster and has not echoed *)
O17(self) ==
  /\ V1[self] = "V1"
  /\ V1' = [ V1 EXCEPT ![self] = "SE" ]
  /\ V3' = V3 \cup { <<self, "ECHO">> }
  /\ UNCHANGED << V4, V5 >>

(* enough echoes to relay one, but not enough to accept *)
O18(self) ==
  /\ V1[self] \in { "V0", "V1" }
  /\ Cardinality(V2'[self]) >= N - 2 * T
  /\ Cardinality(V2'[self]) < N - T
  /\ V1' = [ V1 EXCEPT ![self] = "SE" ]
  /\ V3' = V3 \cup { <<self, "ECHO">> }
  /\ UNCHANGED << V4, V5 >>

(* enough echoes to accept, the process has not echoed yet *)
O19(self) ==
  /\ V1[self] \in { "V0", "V1" }
  /\ Cardinality(V2'[self]) >= N - T
  /\ V1' = [ V1 EXCEPT ![self] = "AC" ]
  /\ V3' = V3 \cup { <<self, "ECHO">> }
  /\ UNCHANGED << V4, V5 >>

(* enough echoes to accept, the process has echoed before *)
O20(self) ==
  /\ V1[self] = "SE"
  /\ Cardinality(V2'[self]) >= N - T
  /\ V1' = [ V1 EXCEPT ![self] = "AC" ]
  /\ UNCHANGED << V3, V4, V5 >>

(***************************************************************************)
(* A step of a correct process: receive and then react exactly once.       *)
(***************************************************************************)
A1(self) ==
  /\ O9(self, TRUE)
  /\ \/ O17(self)
     \/ O18(self)
     \/ O19(self)
     \/ O20(self)

(* the same step, but receiving only messages of correct senders *)
O10(self) ==
  /\ O9(self, FALSE)
  /\ \/ O17(self)
     \/ O18(self)
     \/ O19(self)
     \/ O20(self)

(* the process has accepted *)
O11(self) == V1[self] = "AC"

Next ==
  \/ \E self \in V4 : A1(self)
  \/ UNCHANGED O7

Spec == Init /\ [][Next]_O7 /\ WF_O7(\E self \in V4 : O10(self))

(* the behaviour in which the broadcaster never sent the value *)
O13 == O6 /\ [][Next]_O7

(***************************************************************************)
(* Invariants.                                                             *)
(***************************************************************************)
O14 ==                                  \* the state domains
  /\ V1 \in [ O1 -> O4 ]
  /\ V2 \in [ O1 -> SUBSET (O1 \X O5) ]
  /\ V3 \in SUBSET (O1 \X O5)
  /\ V4 \in SUBSET O1
  /\ V5 \in SUBSET O1

O3 ==                                   \* the partition and the fault bounds
  /\ V4 \cup V5 = O1
  /\ V4 \cap V5 = {}
  /\ Cardinality(V5) = F
  /\ Cardinality(V4) = N - F

(***************************************************************************)
(* The properties of reliable broadcast.                                   *)
(***************************************************************************)

(* unforgeability, as an invariant of the no-broadcast behaviour *)
O2 == \A i \in V4 : V1[i] # "AC"

(* correctness: if every correct process received the value from the
   broadcaster, then every correct process eventually accepts *)
O12 == (\A i \in V4 : V1[i] = "V1") => <>(\A i \in V4 : V1[i] = "AC")

(* relay: if a correct process accepts, then every correct process
   eventually accepts *)
O16 == [] ((\E i \in V4 : V1[i] = "AC") => <>(\A i \in V4 : V1[i] = "AC"))

(* unforgeability: if no correct process received the value from the
   broadcaster, then no correct process ever accepts *)
O15 == (\A i \in V4 : V1[i] = "V0") => [](\A i \in V4 : V1[i] # "AC")

=======================================================================
