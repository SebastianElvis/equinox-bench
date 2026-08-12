---------------------------- MODULE Solution ----------------------------
(* One round of asynchronous authenticated reliable broadcast among        *)
(* processes 1..N, with at most T (exactly F) Byzantine processes.         *)

EXTENDS Naturals, FiniteSets

CONSTANTS N, T, F

ASSUME /\ N \in Nat /\ T \in Nat /\ F \in Nat
       /\ N > 3 * T
       /\ T >= F
       /\ F >= 0

(* --------------------------------------------------------------------- *)
(* Variables.                                                            *)
(*   V1 - local state of every process (correct or faulty)               *)
(*   V2 - the set of correct processes (fixed after Init)                *)
(*   V3 - the set of faulty processes (fixed after Init)                 *)
(*   V4 - per-process set of received (authenticated) echo senders       *)
(*   V5 - the set of correct senders whose echo has actually been sent   *)
(* --------------------------------------------------------------------- *)
VARIABLES V1, V2, V3, V4, V5

LocalStates == {"NoValue", "Received", "Echoed", "Accepted"}

(* O7  - the finite process-index domain, also used as the echo alphabet *)
(*       since an echo message is identified solely by its sender.      *)
O7 == 1 .. N

(* O13 - the tuple of all state variables. *)
O13 == <<V1, V2, V3, V4, V5>>

(* O14 - the domains of every variable (a TypeOK-style invariant). *)
O14 == /\ V1 \in [O7 -> LocalStates]
       /\ V2 \subseteq O7
       /\ V3 \subseteq O7
       /\ V4 \in [O7 -> SUBSET O7]
       /\ V5 \subseteq O7

(* O3  - the correct/faulty partition and the cardinality assumptions. *)
O3 == /\ N > 3 * T
      /\ T >= F
      /\ F >= 0
      /\ V2 \cap V3 = {}
      /\ V2 \cup V3 = O7
      /\ Cardinality(V3) = F

(* O4  - lower echo threshold: enough echoes to relay without having     *)
(*       personally received the value.                                  *)
O4 == N - 2 * T

(* O5  - accept threshold: enough echoes to accept.                      *)
O5 == N - T

(* O8  - the echoes that faulty identities may forge, i.e. any echo      *)
(*       bearing a faulty process's own identity.                        *)
O8 == V3

(* O15 - the restricted initialization: every process starts without     *)
(*       having received the broadcaster's initial value.                *)
O15 == \A p \in O7 : V1[p] = "NoValue"

(* --------------------------------------------------------------------- *)
(* Initialization.                                                       *)
(* --------------------------------------------------------------------- *)
Init ==
  /\ V3 \in {S \in SUBSET O7 : Cardinality(S) = F}
  /\ V2 = O7 \ V3
  /\ V1 \in [O7 -> {"NoValue", "Received"}]
  /\ V4 = [p \in O7 |-> {}]
  /\ V5 = {}

(* --------------------------------------------------------------------- *)
(* Receive step: a correct process self enlarges its received set with   *)
(* any subset of echoes truly sent by correct processes (V5) and, when   *)
(* includeByz is TRUE, any subset of echoes faulty identities can forge  *)
(* on their own behalf (O8). Faulty identities can never masquerade as   *)
(* correct senders.                                                      *)
(* --------------------------------------------------------------------- *)
O9(self, includeByz) ==
  \E S1 \in SUBSET V5, S2 \in SUBSET (IF includeByz THEN O8 ELSE {}) :
     V4' = [V4 EXCEPT ![self] = V4[self] \cup S1 \cup S2]

(* O20 - self has not yet echoed (nor accepted). *)
O20(self) == V1[self] \in {"NoValue", "Received"}

(* O19 - number of distinct echoes self has received, evaluated against  *)
(* the just-updated (primed) received set, i.e. after the receive step.  *)
O19(self) == Cardinality(V4'[self])

(* O10 - reaction 1: initially received the value and has not echoed. *)
O10(self) ==
  /\ O20(self)
  /\ V1[self] = "Received"
  /\ V1' = [V1 EXCEPT ![self] = "Echoed"]
  /\ V5' = V5 \cup {self}

(* O11 - reaction 2: not echoed, [O4, O5) distinct echoes received. *)
O11(self) ==
  /\ O20(self)
  /\ O19(self) >= O4
  /\ O19(self) < O5
  /\ V1' = [V1 EXCEPT ![self] = "Echoed"]
  /\ V5' = V5 \cup {self}

(* O17 - reaction 3: not echoed, at least O5 distinct echoes received. *)
O17(self) ==
  /\ O20(self)
  /\ O19(self) >= O5
  /\ V1' = [V1 EXCEPT ![self] = "Accepted"]
  /\ V5' = V5 \cup {self}

(* O18 - reaction 4: already echoed, accepts without sending another echo. *)
O18(self) ==
  /\ V1[self] = "Echoed"
  /\ O19(self) >= O5
  /\ V1' = [V1 EXCEPT ![self] = "Accepted"]
  /\ V5' = V5

(* A1 - the full per-process step: receive (possibly including forged    *)
(* faulty echoes) followed by exactly one applicable local reaction.     *)
A1(self) ==
  /\ self \in V2
  /\ O9(self, TRUE)
  /\ (O10(self) \/ O11(self) \/ O17(self) \/ O18(self))
  /\ UNCHANGED <<V2, V3>>

(* O6 - the aggregate correct-process step restricted to receiving only  *)
(* messages from correct senders (no forged faulty echoes). This is the  *)
(* action that fairness is required of.                                  *)
O6 ==
  \E self \in V2 :
     /\ O9(self, FALSE)
     /\ (O10(self) \/ O11(self) \/ O17(self) \/ O18(self))
     /\ UNCHANGED <<V2, V3>>

Next == \E self \in V2 : A1(self)

Spec == Init /\ [][Next]_O13 /\ WF_O13(O6)

(* --------------------------------------------------------------------- *)
(* Properties.                                                           *)
(* --------------------------------------------------------------------- *)

(* O1 - every correct process initially received the value. *)
O1 == \A p \in V2 : V1[p] = "Received"

(* O2 - Correctness: if all correct processes initially received the     *)
(* value, eventually all correct processes accept.                       *)
O2 == O1 => <>(\A p \in V2 : V1[p] = "Accepted")

(* O12 - Relay: once one correct process accepts, eventually all correct *)
(* processes accept.                                                     *)
O12 ==
  [] ( (\E p \in V2 : V1[p] = "Accepted")
         => <>(\A p \in V2 : V1[p] = "Accepted") )

(* O16 - Unforgeability: when no correct process initially received the  *)
(* value, no correct process ever accepts.                               *)
O16 == O15 => [](~ \E p \in V2 : V1[p] = "Accepted")

=============================================================================
