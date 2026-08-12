---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* The Moses-Patkin Boulangerie mutual-exclusion algorithm: a variant of  *)
(* Lamport's Bakery algorithm that only assumes safe (not atomic) shared  *)
(* registers.  Each process examines its peers one at a time (sequential  *)
(* scan), and while waiting on a peer it may dismiss that peer if the     *)
(* peer's ticket reads zero, if the examining process has lexicographic   *)
(* priority, or if two successive reads of the peer's ticket disagree     *)
(* (which, since a peer only ever writes unstably while resetting its own *)
(* ticket to zero on the way out, safely signals that the peer is no      *)
(* longer a threat).                                                      *)
(***************************************************************************)
EXTENDS Integers, FiniteSets

CONSTANTS N, MaxNat

Procs == 1..N
ProcSet == Procs

(* Finite substitute for Nat, installed by the .cfg CONSTANT override so  *)
(* that arbitrary-write actions (which existentially quantify over Nat)   *)
(* remain finite-state for TLC.  MaxNat also bounds every settled ticket. *)
NatOverride == 0..MaxNat

O2 == 0..MaxNat
O1 == {-1} \cup O2

States == {"ncs", "e1", "e2", "e3", "e4", "w1", "w2", "cs", "exit"}

VARIABLES V1, V2, V3, V4, V5, V6, V7
(* V1 - pc: control state of each process.                                *)
(* V2 - max: scratch register holding the largest ticket scanned so far.  *)
(* V3 - flag: the "choosing" boolean.                                     *)
(* V4 - unchecked: the set of peers still to be examined this entry.      *)
(* V5 - peer: the peer currently being examined (valid while pc = w2).    *)
(* V6 - prev: the last ticket value observed while waiting on a peer,     *)
(*      or -1 before the first observation of the current peer.          *)
(* V7 - number: each process's own ticket.                                *)

vars == <<V1, V2, V3, V4, V5, V6, V7>>

Before(i, j) == \/ V7[i] < V7[j]
                \/ (V7[i] = V7[j] /\ i < j)

TypeOK ==
  /\ V1 \in [Procs -> States]
  /\ V2 \in [Procs -> O2]
  /\ V3 \in [Procs -> BOOLEAN]
  /\ V4 \in [Procs -> SUBSET Procs]
  /\ V5 \in [Procs -> Procs]
  /\ V6 \in [Procs -> O1]
  /\ V7 \in [Procs -> O2]

Init ==
  /\ V1 = [self \in Procs |-> "ncs"]
  /\ V2 = [self \in Procs |-> 0]
  /\ V3 = [self \in Procs |-> FALSE]
  /\ V4 = [self \in Procs |-> {}]
  /\ V5 = [self \in Procs |-> self]
  /\ V6 = [self \in Procs |-> -1]
  /\ V7 = [self \in Procs |-> 0]

ncs(self) ==
  /\ V1[self] = "ncs"
  /\ V1' = [V1 EXCEPT ![self] = "e1"]
  /\ UNCHANGED <<V2, V3, V4, V5, V6, V7>>

e1(self) ==
  /\ V1[self] = "e1"
  /\ V3' = [V3 EXCEPT ![self] = TRUE]
  /\ V1' = [V1 EXCEPT ![self] = "e2"]
  /\ UNCHANGED <<V2, V4, V5, V6, V7>>

e2(self) ==
  /\ V1[self] = "e2"
  /\ V2' = [V2 EXCEPT ![self] =
              CHOOSE m \in {V7[p] : p \in Procs} :
                \A p \in Procs : V7[p] <= m]
  /\ V1' = [V1 EXCEPT ![self] = "e3"]
  /\ UNCHANGED <<V3, V4, V5, V6, V7>>

(* Arbitrary safe-register writes, finally settling at V2[self] + 1.      *)
e3(self) ==
  /\ V1[self] = "e3"
  /\ \/ /\ \E v \in Nat : V7' = [V7 EXCEPT ![self] = v]
        /\ UNCHANGED V1
     \/ /\ V2[self] + 1 \in O2
        /\ V7' = [V7 EXCEPT ![self] = V2[self] + 1]
        /\ V1' = [V1 EXCEPT ![self] = "e4"]
  /\ UNCHANGED <<V2, V3, V4, V5, V6>>

e4(self) ==
  /\ V1[self] = "e4"
  /\ V3' = [V3 EXCEPT ![self] = FALSE]
  /\ V4' = [V4 EXCEPT ![self] =
              IF V7[self] = 1
                THEN {p \in Procs : p < self}
                ELSE Procs \ {self}]
  /\ V1' = [V1 EXCEPT ![self] = "w1"]
  /\ UNCHANGED <<V2, V5, V6, V7>>

w1(self) ==
  /\ V1[self] = "w1"
  /\ \/ /\ V4[self] = {}
        /\ V1' = [V1 EXCEPT ![self] = "cs"]
        /\ UNCHANGED <<V5, V6>>
     \/ /\ \E j \in V4[self] :
             /\ V3[j] = FALSE
             /\ V5' = [V5 EXCEPT ![self] = j]
        /\ V6' = [V6 EXCEPT ![self] = -1]
        /\ V1' = [V1 EXCEPT ![self] = "w2"]
  /\ UNCHANGED <<V2, V3, V4, V7>>

w2(self) ==
  /\ V1[self] = "w2"
  /\ LET j == V5[self]
         cur == V7[j]
     IN
       \/ /\ \/ cur = 0
             \/ Before(self, j)
             \/ (V6[self] # -1 /\ cur # V6[self])
          /\ V4' = [V4 EXCEPT ![self] = V4[self] \ {j}]
          /\ V6' = [V6 EXCEPT ![self] = -1]
          /\ V1' = [V1 EXCEPT ![self] = "w1"]
       \/ /\ cur # 0
          /\ ~Before(self, j)
          /\ V6[self] = -1 \/ cur = V6[self]
          /\ V6' = [V6 EXCEPT ![self] = cur]
          /\ UNCHANGED V1
          /\ UNCHANGED V4
  /\ UNCHANGED <<V2, V3, V5, V7>>

cs(self) ==
  /\ V1[self] = "cs"
  /\ V1' = [V1 EXCEPT ![self] = "exit"]
  /\ UNCHANGED <<V2, V3, V4, V5, V6, V7>>

exit(self) ==
  /\ V1[self] = "exit"
  /\ \/ /\ \E v \in Nat : V7' = [V7 EXCEPT ![self] = v]
        /\ UNCHANGED V1
     \/ /\ V7' = [V7 EXCEPT ![self] = 0]
        /\ V1' = [V1 EXCEPT ![self] = "ncs"]
  /\ UNCHANGED <<V2, V3, V4, V5, V6>>

p(self) ==
  \/ ncs(self)
  \/ e1(self)
  \/ e2(self)
  \/ e3(self)
  \/ e4(self)
  \/ w1(self)
  \/ w2(self)
  \/ cs(self)
  \/ exit(self)

Next == \E self \in Procs : p(self)

Spec == Init /\ [][Next]_vars
          /\ \A self \in Procs : WF_vars(V1[self] # "ncs" /\ p(self))

MutualExclusion ==
  \A i, j \in Procs : i # j => ~(V1[i] = "cs" /\ V1[j] = "cs")

IInv ==
  \A i \in Procs :
    V1[i] = "cs" =>
      \A j \in Procs \ {i} : V7[j] = 0 \/ Before(i, j)

Inv == TypeOK /\ MutualExclusion /\ IInv

Trying(i) == V1[i] \in {"e1", "e2", "e3", "e4", "w1", "w2"}

DeadlockFree ==
  (\E i \in Procs : Trying(i)) ~> (\E j \in Procs : V1[j] = "cs")

StarvationFree ==
  \A self \in Procs : Trying(self) ~> (V1[self] = "cs")

=============================================================================
