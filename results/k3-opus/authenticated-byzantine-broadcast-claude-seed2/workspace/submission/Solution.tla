-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* One round of asynchronous authenticated reliable broadcast (echo        *)
(* broadcast) among the processes 1..N, at most T of which are Byzantine   *)
(* and exactly F of which are chosen faulty in every initial state.        *)
(*                                                                         *)
(* The broadcaster itself is not modelled: every process simply starts in  *)
(* a local state that records whether it received the broadcaster's        *)
(* initial value ("V1") or not ("V0").                                     *)
(*                                                                         *)
(* Observable state:                                                       *)
(*   V1 - the set of correct processes           (immutable)               *)
(*   V2 - the set of faulty (Byzantine) processes(immutable)               *)
(*   V3 - the local state of every process, in {"V0","V1","SE","AC"}       *)
(*   V4 - the set of authenticated echoes received by every process        *)
(*   V5 - the set of echoes sent by the correct processes                  *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS N,        \* the number of processes
          T,        \* an upper bound on the number of Byzantine processes
          F         \* the number of Byzantine processes in this run

VARIABLES V1,       \* Corr:   the correct processes
          V2,       \* Faulty: the Byzantine processes
          V3,       \* pc:     the local state of each process
          V4,       \* rcvd:   the messages received by each process
          V5        \* sent:   the messages sent by the correct processes

ASSUME N \in Nat /\ T \in Nat /\ F \in Nat
ASSUME (N > 3 * T) /\ (T >= F) /\ (F >= 0)

(***************************************************************************)
(* Static sets.                                                            *)
(***************************************************************************)
O1 == 1 .. N                              \* Proc:     all the processes
O4 == { "V0", "V1", "SE", "AC" }          \* Location: the local states
O5 == { "ECHO" }                          \* M:        the message types

O7 == << V1, V2, V3, V4, V5 >>            \* vars

(***************************************************************************)
(* The echoes the faulty identities can produce on their own.  An echo     *)
(* carries the authenticated identity of its sender, so a faulty process   *)
(* can never sign a message on behalf of a correct one.                    *)
(***************************************************************************)
O8 == { <<p, "ECHO">> : p \in V2 }        \* ByzMsgs

(***************************************************************************)
(* A receive step of a correct process.  The received set only grows: it   *)
(* is enlarged by an arbitrary subset of the echoes already sent by the    *)
(* correct processes and -- if includeByz is TRUE -- of the echoes the     *)
(* faulty identities can forge on their own behalf.                        *)
(***************************************************************************)
O9(self, includeByz) ==                   \* Receive(self, includeByz)
    \/ /\ includeByz
       /\ \E newmsgs \in SUBSET (V5 \cup O8) :
             V4' = [ V4 EXCEPT ![self] = V4[self] \cup newmsgs ]
    \/ /\ ~includeByz
       /\ \E newmsgs \in SUBSET V5 :
             V4' = [ V4 EXCEPT ![self] = V4[self] \cup newmsgs ]

(***************************************************************************)
(* The local reactions.  All the guards on the received messages speak     *)
(* about the set received after the receive step of the very same step.    *)
(***************************************************************************)

\* UponV1: the process received the initial value and has not echoed yet.
O10(self) ==
    /\ V3[self] = "V1"
    /\ V3' = [ V3 EXCEPT ![self] = "SE" ]
    /\ V5' = V5 \cup { <<self, "ECHO">> }

\* UponNonFaulty: enough echoes to relay one, not enough to accept.
O11(self) ==
    /\ V3[self] \in { "V0", "V1" }
    /\ Cardinality(V4'[self]) >= N - 2 * T
    /\ Cardinality(V4'[self]) < N - T
    /\ V3' = [ V3 EXCEPT ![self] = "SE" ]
    /\ V5' = V5 \cup { <<self, "ECHO">> }

\* UponAcceptNotSent: enough echoes to accept before having echoed.
O17(self) ==
    /\ V3[self] \in { "V0", "V1" }
    /\ Cardinality(V4'[self]) >= N - T
    /\ V3' = [ V3 EXCEPT ![self] = "AC" ]
    /\ V5' = V5 \cup { <<self, "ECHO">> }

\* UponAccept: a process that already echoed accepts, without echoing again.
O18(self) ==
    /\ V3[self] = "SE"
    /\ Cardinality(V4'[self]) >= N - T
    /\ V3' = [ V3 EXCEPT ![self] = "AC" ]
    /\ V5' = V5

(***************************************************************************)
(* A step of a correct process: receive, then apply one reaction.          *)
(***************************************************************************)
A1(self) ==                               \* Step(self)
    /\ O9(self, TRUE)
    /\ \/ O10(self)
       \/ O11(self)
       \/ O17(self)
       \/ O18(self)
    /\ UNCHANGED << V1, V2 >>

\* A step in which self receives messages of the correct processes only.
O19(self) ==
    /\ A1(self)
    /\ O9(self, FALSE)

\* The process has accepted.
O20(self) == V3[self] = "AC"

(***************************************************************************)
(* Initial states.  Nothing has been sent or received, the faulty          *)
(* processes are chosen (exactly F of them), and every process             *)
(* independently did or did not receive the initial value.                 *)
(***************************************************************************)
Init ==
    /\ V2 \in SUBSET O1
    /\ Cardinality(V2) = F
    /\ V1 = O1 \ V2
    /\ V3 \in [ O1 -> { "V0", "V1" } ]
    /\ V4 = [ i \in O1 |-> {} ]
    /\ V5 = {}

\* InitNoBcast: nobody received the initial value of the broadcaster.
O6 ==
    /\ Init
    /\ V3 = [ i \in O1 |-> "V0" ]

Next ==
    \/ \E self \in V1 : A1(self)
    \/ UNCHANGED O7

Spec ==
    /\ Init
    /\ [][Next]_O7
    /\ WF_O7(\E self \in V1 : O19(self))

\* SpecNoBcast: the safety specification, no fairness required.
O13 ==
    /\ O6
    /\ [][Next]_O7

(***************************************************************************)
(* Invariants.                                                             *)
(***************************************************************************)

\* TypeOK: the domains of the state components.
O14 ==
    /\ V1 \subseteq O1
    /\ V2 \subseteq O1
    /\ V3 \in [ O1 -> O4 ]
    /\ V4 \in [ O1 -> SUBSET (O1 \X O5) ]
    /\ V5 \subseteq (O1 \X O5)

\* The partition of the processes and the cardinality assumptions.
O3 ==
    /\ V1 \cup V2 = O1
    /\ V1 \cap V2 = {}
    /\ Cardinality(V2) = F
    /\ Cardinality(V1) = N - F
    /\ N > 3 * T
    /\ T >= F
    /\ F >= 0

(***************************************************************************)
(* The properties of reliable broadcast.                                   *)
(***************************************************************************)

\* Correctness: if every correct process received the initial value,
\* then eventually every correct process accepts.
O2 ==
    (\A i \in V1 : V3[i] = "V1") => <>(\A i \in V1 : V3[i] = "AC")

\* Relay: as soon as one correct process accepts, eventually all do.
O12 ==
    [] ((\E i \in V1 : V3[i] = "AC") => <>(\A i \in V1 : V3[i] = "AC"))

\* Unforgeability (state predicate): no correct process has accepted.
O16 ==
    \A i \in V1 : V3[i] # "AC"

\* Unforgeability: if no correct process received the initial value,
\* then no correct process ever accepts.
O15 ==
    (\A i \in V1 : V3[i] = "V0") => [] (\A i \in V1 : V3[i] # "AC")

=================================================================================
