-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* The Moses-Patkin "Boulangerie" mutual-exclusion algorithm for N         *)
(* processes, written directly in TLA+ (no PlusCal translation step).      *)
(*                                                                         *)
(* The algorithm is the Bakery algorithm refined so that it is correct for *)
(* *safe* registers: a read that overlaps a write may return an arbitrary  *)
(* value of the register's type.  A write is therefore modelled as a       *)
(* sequence of arbitrary writes followed by the write of the intended      *)
(* value.  Processes examine their peers one at a time (the examination of *)
(* the peers is sequentialized), so every read of a shared register is a   *)
(* separate step.                                                          *)
(*                                                                         *)
(* Variables (bakery meanings):                                            *)
(*   V3 : num       - the ticket of each process (0 = not competing)       *)
(*   V1 : flag      - TRUE while a process is choosing its ticket          *)
(*   V5 : pc        - control location of each process                     *)
(*   V7 : unchecked - the peers a process still has to examine             *)
(*   V2 : max       - the largest ticket seen while scanning               *)
(*   V4 : nxt       - the peer currently being waited for                  *)
(*   V6 : previous  - the ticket last observed for that peer, or -1 before *)
(*                    the first observation of the current peer            *)
(***************************************************************************)
EXTENDS Integers

CONSTANTS N,        \* the number of processes
          MaxNat    \* bound on the tickets, giving TLC a finite domain

Procs == 1 .. N

VARIABLES V3,   \* num
          V1,   \* flag
          V5,   \* pc
          V7,   \* unchecked
          V2,   \* max
          V4,   \* nxt
          V6    \* previous

vars == << V3, V1, V5, V7, V2, V4, V6 >>

ProcSet == Procs

(***************************************************************************)
(* Finite substitute for Nat used when model checking, and the state       *)
(* constraint that bounds the tickets.                                     *)
(***************************************************************************)
O1 == 0 .. MaxNat

NatOverride == O1

O2 == \A i \in Procs : V3[i] < MaxNat

(***************************************************************************)
(* << V3[i], i >> lexicographically precedes << V3[j], j >>.               *)
(***************************************************************************)
Before(i, j) == \/ V3[i] < V3[j]
                \/ /\ V3[i] = V3[j]
                   /\ i < j

Init == /\ V3 = [i \in Procs |-> 0]
        /\ V1 = [i \in Procs |-> FALSE]
        /\ V7 = [self \in Procs |-> {}]
        /\ V2 = [self \in Procs |-> 0]
        /\ V4 = [self \in Procs |-> 1]
        /\ V6 = [self \in Procs |-> -1]
        /\ V5 = [self \in ProcSet |-> "ncs"]

(***************************************************************************)
(* The noncritical section.                                                *)
(***************************************************************************)
ncs(self) == /\ V5[self] = "ncs"
             /\ TRUE
             /\ V5' = [V5 EXCEPT ![self] = "e1"]
             /\ UNCHANGED << V3, V1, V7, V2, V4, V6 >>

(***************************************************************************)
(* Setting the choosing flag.  The flag is a safe register, so it may      *)
(* assume arbitrary (boolean) values until the write settles on TRUE.      *)
(***************************************************************************)
e1(self) == /\ V5[self] = "e1"
            /\ \/ /\ V1' = [V1 EXCEPT ![self] = ~V1[self]]
                  /\ V5' = [V5 EXCEPT ![self] = "e1"]
                  /\ UNCHANGED << V7, V2 >>
               \/ /\ V1' = [V1 EXCEPT ![self] = TRUE]
                  /\ V7' = [V7 EXCEPT ![self] = Procs \ {self}]
                  /\ V2' = [V2 EXCEPT ![self] = 0]
                  /\ V5' = [V5 EXCEPT ![self] = "e2"]
            /\ UNCHANGED << V3, V4, V6 >>

(***************************************************************************)
(* Reading the peers' tickets, one at a time, to compute their maximum.    *)
(***************************************************************************)
e2(self) == /\ V5[self] = "e2"
            /\ IF V7[self] # {}
                  THEN /\ \E i \in V7[self] :
                             /\ V7' = [V7 EXCEPT ![self] = V7[self] \ {i}]
                             /\ IF V3[i] > V2[self]
                                   THEN V2' = [V2 EXCEPT ![self] = V3[i]]
                                   ELSE V2' = V2
                       /\ V5' = [V5 EXCEPT ![self] = "e2"]
                  ELSE /\ V5' = [V5 EXCEPT ![self] = "e3"]
                       /\ UNCHANGED << V7, V2 >>
            /\ UNCHANGED << V3, V1, V4, V6 >>

(***************************************************************************)
(* Writing the ticket.  Being a safe register, it may assume arbitrary     *)
(* values until the write settles on V2[self] + 1.                         *)
(***************************************************************************)
e3(self) == /\ V5[self] = "e3"
            /\ \/ /\ \E k \in Nat : V3' = [V3 EXCEPT ![self] = k]
                  /\ V5' = [V5 EXCEPT ![self] = "e3"]
               \/ /\ V3' = [V3 EXCEPT ![self] = V2[self] + 1]
                  /\ V5' = [V5 EXCEPT ![self] = "e4"]
            /\ UNCHANGED << V1, V7, V2, V4, V6 >>

(***************************************************************************)
(* Clearing the choosing flag and initializing the set of peers to be      *)
(* examined.  A process holding ticket 1 saw only zero tickets, so it need *)
(* examine only the processes with smaller identifiers.                    *)
(***************************************************************************)
e4(self) == /\ V5[self] = "e4"
            /\ \/ /\ V1' = [V1 EXCEPT ![self] = ~V1[self]]
                  /\ V5' = [V5 EXCEPT ![self] = "e4"]
                  /\ UNCHANGED V7
               \/ /\ V1' = [V1 EXCEPT ![self] = FALSE]
                  /\ V7' = [V7 EXCEPT ![self] =
                              IF V3[self] = 1
                                THEN {i \in Procs : i < self}
                                ELSE Procs \ {self}]
                  /\ V5' = [V5 EXCEPT ![self] = "w1"]
            /\ UNCHANGED << V3, V2, V4, V6 >>

(***************************************************************************)
(* Choosing the next peer to wait for and waiting until it is not          *)
(* choosing.  No ticket of that peer has been observed yet.                *)
(***************************************************************************)
w1(self) == /\ V5[self] = "w1"
            /\ IF V7[self] # {}
                  THEN /\ \E i \in V7[self] : V4' = [V4 EXCEPT ![self] = i]
                       /\ ~ V1[V4'[self]]
                       /\ V6' = [V6 EXCEPT ![self] = -1]
                       /\ V5' = [V5 EXCEPT ![self] = "w2"]
                  ELSE /\ V5' = [V5 EXCEPT ![self] = "cs"]
                       /\ UNCHANGED << V4, V6 >>
            /\ UNCHANGED << V3, V1, V7, V2 >>

(***************************************************************************)
(* Waiting for the chosen peer.  It can be dismissed if it holds no        *)
(* ticket, if this process has lexicographic priority, or if two           *)
(* successive reads of its ticket returned different values -- the last    *)
(* condition is what makes the algorithm correct for safe registers.       *)
(* Otherwise the peer's ticket is remembered and read again.               *)
(***************************************************************************)
w2(self) == /\ V5[self] = "w2"
            /\ \/ /\ \/ V3[V4[self]] = 0
                     \/ Before(self, V4[self])
                     \/ /\ V6[self] # -1
                        /\ V3[V4[self]] # V6[self]
                  /\ V7' = [V7 EXCEPT ![self] = V7[self] \ {V4[self]}]
                  /\ V5' = [V5 EXCEPT ![self] = "w1"]
                  /\ UNCHANGED V6
               \/ /\ V6' = [V6 EXCEPT ![self] = V3[V4[self]]]
                  /\ V5' = [V5 EXCEPT ![self] = "w2"]
                  /\ UNCHANGED V7
            /\ UNCHANGED << V3, V1, V2, V4 >>

(***************************************************************************)
(* The critical section.                                                   *)
(***************************************************************************)
cs(self) == /\ V5[self] = "cs"
            /\ TRUE
            /\ V5' = [V5 EXCEPT ![self] = "exit"]
            /\ UNCHANGED << V3, V1, V7, V2, V4, V6 >>

(***************************************************************************)
(* Releasing the ticket, again with arbitrary intermediate values.         *)
(***************************************************************************)
exit(self) == /\ V5[self] = "exit"
              /\ \/ /\ \E k \in Nat : V3' = [V3 EXCEPT ![self] = k]
                    /\ V5' = [V5 EXCEPT ![self] = "exit"]
                 \/ /\ V3' = [V3 EXCEPT ![self] = 0]
                    /\ V5' = [V5 EXCEPT ![self] = "ncs"]
              /\ UNCHANGED << V1, V7, V2, V4, V6 >>

p(self) == \/ ncs(self) \/ e1(self) \/ e2(self) \/ e3(self) \/ e4(self)
           \/ w1(self)  \/ w2(self) \/ cs(self) \/ exit(self)

Next == \E self \in Procs : p(self)

Spec == /\ Init
        /\ [][Next]_vars
        /\ \A self \in Procs :
              WF_vars((V5[self] # "ncs") /\ p(self))

-----------------------------------------------------------------------------
(***************************************************************************)
(* Correctness properties.                                                 *)
(***************************************************************************)
TypeOK == /\ V3 \in [Procs -> Nat]
          /\ V1 \in [Procs -> BOOLEAN]
          /\ V7 \in [Procs -> SUBSET Procs]
          /\ V2 \in [Procs -> Nat]
          /\ V4 \in [Procs -> Procs]
          /\ V6 \in [Procs -> Nat \cup {-1}]
          /\ V5 \in [Procs -> {"ncs", "e1", "e2", "e3", "e4",
                               "w1", "w2", "cs", "exit"}]

MutualExclusion == \A i, j \in Procs :
                     (i # j) => ~ (V5[i] = "cs" /\ V5[j] = "cs")

IInv ==
  /\ \A i \in Procs :
       /\ (V5[i] \in {"ncs", "e1", "e2"}) => (V3[i] = 0)
       /\ (V5[i] \in {"e4", "w1", "w2", "cs"}) => (V3[i] # 0)
       /\ (V5[i] \in {"e2", "e3"}) => V1[i]
       /\ (V5[i] \in {"ncs", "w1", "w2", "cs", "exit"}) => ~ V1[i]
       /\ V7[i] \subseteq (Procs \ {i})
       /\ (V5[i] \in {"ncs", "e1", "e3", "e4", "cs", "exit"}) => (V7[i] = {})
       /\ (V5[i] = "w2") => (V4[i] \in V7[i])
       /\ (V5[i] \in {"w1", "w2", "cs"}) => (V2[i] < V3[i])
       /\ (V5[i] \in {"w1", "w2", "cs"} /\ V3[i] = 1) =>
             (V7[i] \subseteq {j \in Procs : j < i})
  /\ \A i \in Procs :
       (V5[i] = "cs") => \A j \in Procs \ {i} : V5[j] # "cs"

Inv == TypeOK /\ IInv

(***************************************************************************)
(* Progress properties.  Note that weak fairness of a process's combined   *)
(* action does not force the write of a safe register to settle: a process *)
(* that keeps writing arbitrary values at e1, e3, e4 or exit takes         *)
(* infinitely many steps of p(self), so it is weakly fair.  Both progress  *)
(* properties therefore fail for the algorithm as modelled, which is why   *)
(* Solution.cfg asserts only the safety properties.                        *)
(***************************************************************************)
Trying(i) == V5[i] \in {"e1", "e2", "e3", "e4", "w1", "w2"}

DeadlockFree == (\E i \in Procs : Trying(i)) ~> (\E i \in Procs : V5[i] = "cs")

StarvationFree == \A i \in Procs : Trying(i) ~> (V5[i] = "cs")
=============================================================================
