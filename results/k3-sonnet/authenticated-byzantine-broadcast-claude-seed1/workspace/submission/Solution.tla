---------------------------- MODULE Solution ----------------------------
(* Asynchronous authenticated reliable broadcast, one round, no broadcaster. *)
EXTENDS Naturals, FiniteSets

CONSTANTS N, T, F

ASSUME /\ N \in Nat /\ T \in Nat /\ F \in Nat
       /\ N > 3 * T
       /\ T >= F
       /\ F >= 0

Proc == 1 .. N

VARIABLES V1, V2, V3, V4, V5
\* V1: correct processes    V2: faulty processes
\* V3: local state per process : "none" | "received" | "echoed" | "accepted"
\* V4: per-process set of received echo senders
\* V5: set of senders whose echo has been sent by a correct process

vars == <<V1, V2, V3, V4, V5>>

O8 == {"none", "received", "echoed", "accepted"}

O14 == /\ V1 \subseteq Proc
       /\ V2 \subseteq Proc
       /\ V3 \in [Proc -> O8]
       /\ V4 \in [Proc -> SUBSET Proc]
       /\ V5 \subseteq Proc

O3 == /\ V1 \cup V2 = Proc
      /\ V1 \cap V2 = {}
      /\ Cardinality(V2) = F
      /\ N > 3 * T
      /\ T >= F
      /\ F >= 0

O4 == \A p \in V1 : V3[p] # "none"
O5 == \A p \in V1 : V3[p] = "accepted"
O7 == \E p \in V1 : V3[p] = "accepted"

Init ==
  \E faultySet \in SUBSET Proc :
    /\ Cardinality(faultySet) = F
    /\ V1 = Proc \ faultySet
    /\ V2 = faultySet
    /\ V3 \in [Proc -> {"none", "received"}]
    /\ V4 = [p \in Proc |-> {}]
    /\ V5 = {}

O6 ==
  \E faultySet \in SUBSET Proc :
    /\ Cardinality(faultySet) = F
    /\ V1 = Proc \ faultySet
    /\ V2 = faultySet
    /\ V3 = [p \in Proc |-> "none"]
    /\ V4 = [p \in Proc |-> {}]
    /\ V5 = {}

\* Receive: enlarge self's received set with correct-sent echoes (V5) and,
\* when includeByz holds, with forged echoes bearing a faulty identity (V2).
O9(self, includeByz) ==
  LET avail == V5 \cup (IF includeByz THEN V2 ELSE {})
  IN \E addl \in SUBSET avail :
       V4' = [V4 EXCEPT ![self] = V4[self] \cup addl]

O10(self) == Cardinality(V4'[self])
O11(self) == V3[self] \in {"echoed", "accepted"}

O17(self) ==
  /\ V3[self] = "received"
  /\ V3' = [V3 EXCEPT ![self] = "echoed"]
  /\ V5' = V5 \cup {self}

O18(self) ==
  /\ V3[self] \in {"none", "received"}
  /\ O10(self) >= N - 2 * T
  /\ O10(self) < N - T
  /\ V3' = [V3 EXCEPT ![self] = "echoed"]
  /\ V5' = V5 \cup {self}

O19(self) ==
  /\ V3[self] \in {"none", "received"}
  /\ O10(self) >= N - T
  /\ V3' = [V3 EXCEPT ![self] = "accepted"]
  /\ V5' = V5 \cup {self}

O20(self) ==
  /\ V3[self] = "echoed"
  /\ O10(self) >= N - T
  /\ V3' = [V3 EXCEPT ![self] = "accepted"]
  /\ V5' = V5

Reaction(self) == O17(self) \/ O18(self) \/ O19(self) \/ O20(self)

A1(self) ==
  /\ self \in V1
  /\ O9(self, TRUE)
  /\ Reaction(self)
  /\ UNCHANGED <<V1, V2>>

\* Aggregate correct-process step that only receives correctly sent echoes.
O1 ==
  \E self \in V1 :
    /\ O9(self, FALSE)
    /\ Reaction(self)
    /\ UNCHANGED <<V1, V2>>

O2 == WF_vars(O1)

Next == (\E self \in V1 : A1(self)) \/ UNCHANGED vars

Spec == Init /\ [][Next]_vars /\ O2

O15 == O6 /\ [][Next]_vars

O16 == \A p \in V1 : V3[p] # "accepted"

O12 == O4 => <>O5
O13 == O7 ~> O5

=============================================================================
