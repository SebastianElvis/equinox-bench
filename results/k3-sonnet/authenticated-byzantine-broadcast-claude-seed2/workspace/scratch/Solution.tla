---------------------------- MODULE Solution ----------------------------
(* One round of asynchronous authenticated reliable (Bracha-style) echo   *)
(* broadcast among N processes, of which exactly F are Byzantine (T >=    *)
(* F >= 0, N > 3T). The broadcaster itself is not modeled; each correct   *)
(* process starts either having or not having received the initial       *)
(* value.                                                                 *)
(*                                                                        *)
(*   V1 - the (immutable) set of correct process ids                     *)
(*   V2 - the (immutable) set of faulty process ids                      *)
(*   V3 - per-process local state: "none", "received", "echoed",         *)
(*        "accepted"                                                     *)
(*   V4 - per-process set of received (authenticated) echo senders       *)
(*   V5 - the global set of echo senders among the correct processes     *)
(*                                                                        *)
EXTENDS Naturals, FiniteSets

CONSTANTS N, T, F

ASSUME /\ N \in Nat /\ T \in Nat /\ F \in Nat
       /\ N > 3 * T
       /\ T >= F
       /\ F >= 0

Procs == 1 .. N
States == {"none", "received", "echoed", "accepted"}

VARIABLES V1, V2, V3, V4, V5

(* O2: the full state tuple, used for stuttering and fairness. *)
O2 == <<V1, V2, V3, V4, V5>>

(* O14: the state domains (a type invariant). *)
O14 == /\ V1 \in SUBSET Procs
       /\ V2 \in SUBSET Procs
       /\ V3 \in [Procs -> States]
       /\ V4 \in [Procs -> SUBSET Procs]
       /\ V5 \in SUBSET Procs

(* O3: the partition of processes into correct/faulty plus the          *)
(* cardinality assumptions on N, T, F.                                  *)
O3 == /\ N > 3 * T
      /\ T >= F
      /\ F >= 0
      /\ V1 \cap V2 = {}
      /\ V1 \cup V2 = Procs
      /\ Cardinality(V2) = F

(* General initial states: correct/faulty partition is chosen with      *)
(* exactly F faulty processes, and every process independently starts   *)
(* either without or with the broadcaster's initial value.              *)
Init == \E faulty \in SUBSET Procs :
          /\ Cardinality(faulty) = F
          /\ V1 = Procs \ faulty
          /\ V2 = faulty
          /\ V3 \in [Procs -> {"none", "received"}]
          /\ V4 = [p \in Procs |-> {}]
          /\ V5 = {}

(* O6: the restricted initialization in which no process (in particular *)
(* no correct process) starts having received the initial value.       *)
O6 == \E faulty \in SUBSET Procs :
        /\ Cardinality(faulty) = F
        /\ V1 = Procs \ faulty
        /\ V2 = faulty
        /\ V3 = [p \in Procs |-> "none"]
        /\ V4 = [p \in Procs |-> {}]
        /\ V5 = {}

(* O9(self, includeByz): a combined receive-then-react step for correct *)
(* process self. The receive step enlarges self's received set with    *)
(* any subset of already-sent correct echoes, plus (when includeByz is  *)
(* TRUE) any subset of echoes that faulty identities could forge on     *)
(* their own behalf. Exactly one applicable local reaction then fires.  *)
O9(self, includeByz) ==
  /\ self \in V1
  /\ \E S \in SUBSET (V5 \cup (IF includeByz THEN V2 ELSE {})) :
       LET newReceived == V4[self] \cup S
           r == Cardinality(newReceived)
       IN \/ /\ V3[self] = "received"
             /\ V3' = [V3 EXCEPT ![self] = "echoed"]
             /\ V4' = [V4 EXCEPT ![self] = newReceived]
             /\ V5' = V5 \cup {self}
          \/ /\ V3[self] \notin {"echoed", "accepted"}
             /\ r >= N - 2 * T
             /\ r < N - T
             /\ V3' = [V3 EXCEPT ![self] = "echoed"]
             /\ V4' = [V4 EXCEPT ![self] = newReceived]
             /\ V5' = V5 \cup {self}
          \/ /\ V3[self] \notin {"echoed", "accepted"}
             /\ r >= N - T
             /\ V3' = [V3 EXCEPT ![self] = "accepted"]
             /\ V4' = [V4 EXCEPT ![self] = newReceived]
             /\ V5' = V5 \cup {self}
          \/ /\ V3[self] = "echoed"
             /\ r >= N - T
             /\ V3' = [V3 EXCEPT ![self] = "accepted"]
             /\ V4' = [V4 EXCEPT ![self] = newReceived]
             /\ V5' = V5
  /\ UNCHANGED <<V1, V2>>

(* A1: the ordinary step of a correct process, able to receive echoes  *)
(* forged by faulty identities as well as echoes actually sent by      *)
(* correct processes. *)
A1(self) == O9(self, TRUE)

Next == (\E self \in V1 : A1(self)) \/ UNCHANGED O2

(* O12: weak fairness of the aggregate correct-process step when only  *)
(* messages from correct senders are ever received (no help from any   *)
(* faulty forgery is assumed for progress). *)
O12 == WF_O2(\E self \in V1 : O9(self, FALSE))

Spec == Init /\ [][Next]_O2 /\ O12

(* O13 (Correctness): if every correct process initially received the  *)
(* value, then eventually every correct process accepts. *)
O13 == (\A c \in V1 : V3[c] = "received") => <>(\A c \in V1 : V3[c] = "accepted")

(* O15 (Relay): once some correct process accepts, eventually every    *)
(* correct process accepts. *)
O15 == (\E c \in V1 : V3[c] = "accepted") ~> (\A c \in V1 : V3[c] = "accepted")

(* O16 (Unforgeability): if no correct process initially received the  *)
(* value, no correct process ever accepts. *)
O16 == (\A c \in V1 : V3[c] # "received") => [](\A c \in V1 : V3[c] # "accepted")

NoAccept == \A c \in V1 : V3[c] # "accepted"
NoEcho == \A c \in V1 : V3[c] # "echoed"

=============================================================================
