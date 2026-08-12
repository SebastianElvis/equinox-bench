--------------------------------- MODULE Solution ---------------------------------
(***************************************************************************)
(* The Moses-Patkin Boulangerie algorithm: a variant of Lamport's Bakery    *)
(* algorithm in which a process that draws the ticket 1 only has to examine *)
(* the processes with smaller identifiers.                                  *)
(*                                                                          *)
(* The shared registers num[i] and flag[i] are *safe* registers: a read     *)
(* that overlaps a write may return an arbitrary value.  This is modelled   *)
(* by letting a writer store arbitrarily many arbitrary intermediate values  *)
(* into num[i] before it settles on the value it means to write.  (The      *)
(* Boolean register flag[i] is safe as well, but a safe Boolean register     *)
(* that is written the value it already holds is indistinguishable from a   *)
(* regular one, so no intermediate values need be modelled for it.)         *)
(*                                                                          *)
(* The examination of the peers is sequentialized: both the maximum scan    *)
(* (e2) and the waiting loop (w1/w2) read one peer at a time.               *)
(*                                                                          *)
(* Variables (bakery names in parentheses):                                 *)
(*    V3 (num)       : the tickets                                          *)
(*    V1 (flag)      : the "I am choosing" flags                            *)
(*    V5 (pc)        : the control state of each process                    *)
(*    V7 (unchecked) : the peers that still have to be examined             *)
(*    V2 (max)       : the largest ticket seen during the scan              *)
(*    V4 (nxt)       : the peer that is currently being waited for          *)
(*    V6 (prev)      : the ticket of that peer as observed by the previous  *)
(*                     read, or -1 if it has not been read yet              *)
(***************************************************************************)
EXTENDS Integers

CONSTANTS N,       \* the number of processes
          MaxNat   \* the bound used for model checking

ASSUME /\ N \in Int  /\ N >= 1
       /\ MaxNat \in Int /\ MaxNat >= 1

(***************************************************************************)
(* TLC cannot enumerate Nat, so the configuration replaces Nat by the       *)
(* finite set NatOverride.  MaxNat therefore supplies the checker domain.   *)
(***************************************************************************)
NatOverride == 0..MaxNat

Procs == 1..N

VARIABLES V3, V1, V5, V7, V2, V4, V6

vars == << V3, V1, V5, V7, V2, V4, V6 >>

ProcSet == (Procs)

Init == /\ V3 = [i \in Procs |-> 0]
        /\ V1 = [i \in Procs |-> FALSE]
        /\ V7 = [self \in ProcSet |-> {}]
        /\ V2 = [self \in ProcSet |-> 0]
        /\ V4 = [self \in ProcSet |-> 1]
        /\ V6 = [self \in ProcSet |-> -1]
        /\ V5 = [self \in ProcSet |-> "ncs"]

(***************************************************************************)
(* The noncritical section.  A process may remain in it forever, so no      *)
(* fairness is required of this action.                                     *)
(***************************************************************************)
ncs(self) == /\ V5[self] = "ncs"
             /\ TRUE
             /\ V5' = [V5 EXCEPT ![self] = "e1"]
             /\ UNCHANGED << V3, V1, V7, V2, V4 , V6 >>

(***************************************************************************)
(* Raise the choosing flag and get ready to scan all the other processes.   *)
(***************************************************************************)
e1(self) == /\ V5[self] = "e1"
            /\ V1' = [V1 EXCEPT ![self] = TRUE]
            /\ V7' = [V7 EXCEPT ![self] = Procs \ {self}]
            /\ V2' = [V2 EXCEPT ![self] = 0]
            /\ V5' = [V5 EXCEPT ![self] = "e2"]
            /\ UNCHANGED << V3, V4, V6 >>

(***************************************************************************)
(* Read the peers one at a time, remembering the largest ticket seen.  A    *)
(* peer that is writing its own ticket may return an arbitrary value.       *)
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
(* Write the ticket max+1.  Because num[self] is a safe register, the write *)
(* may deposit any number of arbitrary intermediate values before the       *)
(* register settles on max+1.                                               *)
(***************************************************************************)
e3(self) == /\ V5[self] = "e3"
            /\ \/ /\ \E k \in Nat : V3' = [V3 EXCEPT ![self] = k]
                  /\ V5' = [V5 EXCEPT ![self] = "e3"]
               \/ /\ V3' = [V3 EXCEPT ![self] = V2[self] + 1]
                  /\ V5' = [V5 EXCEPT ![self] = "e4"]
            /\ UNCHANGED << V1, V7, V2, V4, V6 >>

(***************************************************************************)
(* Lower the choosing flag.  Here is the Boulangerie optimization: a        *)
(* process holding the ticket 1 only examines the processes with smaller    *)
(* identifiers; every other process examines all its peers.                 *)
(***************************************************************************)
e4(self) == /\ V5[self] = "e4"
            /\ V1' = [V1 EXCEPT ![self] = FALSE]
            /\ V7' = [V7 EXCEPT ![self] =
                        IF V3[self] = 1 THEN {j \in Procs : j < self}
                                        ELSE Procs \ {self}]
            /\ V5' = [V5 EXCEPT ![self] = "w1"]
            /\ UNCHANGED << V3, V2, V4, V6 >>

(***************************************************************************)
(* Pick a peer that still has to be examined, wait until it is not          *)
(* choosing, and forget the ticket read for the previous peer.  When there  *)
(* is nothing left to examine, enter the critical section.                  *)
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
(* Wait for the chosen peer.  The peer is dismissed if it holds no ticket,  *)
(* if this process has lexicographic priority, or if two successive reads   *)
(* of the peer's ticket returned different values -- in the last case the   *)
(* peer wrote its ticket after this process had settled its own, so the     *)
(* peer's ticket is bound to be the larger one.  Otherwise the ticket just  *)
(* read is remembered and the peer is read again.                           *)
(***************************************************************************)
Before(i, j) == \/ V3[i] < V3[j]
                \/ /\ V3[i] = V3[j]
                   /\ i < j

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

cs(self) == /\ V5[self] = "cs"
            /\ TRUE
            /\ V5' = [V5 EXCEPT ![self] = "exit"]
            /\ UNCHANGED << V3, V1, V7, V2, V4, V6 >>

(***************************************************************************)
(* Release the ticket.  As in e3, the safe register may hold arbitrary      *)
(* intermediate values before it settles on 0.                              *)
(***************************************************************************)
exit(self) == /\ V5[self] = "exit"
              /\ \/ /\ \E k \in Nat : V3' = [V3 EXCEPT ![self] = k]
                    /\ V5' = [V5 EXCEPT ![self] = "exit"]
                 \/ /\ V3' = [V3 EXCEPT ![self] = 0]
                    /\ V5' = [V5 EXCEPT ![self] = "ncs"]
              /\ UNCHANGED << V1, V7, V2, V4, V6 >>

p(self) == ncs(self) \/ e1(self) \/ e2(self) \/ e3(self) \/ e4(self)
              \/ w1(self) \/ w2(self) \/ cs(self) \/ exit(self)

Next == \E self \in Procs : p(self)

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in Procs : WF_vars((V5[self] # "ncs") /\ p(self))

-----------------------------------------------------------------------------

(***************************************************************************)
(* The tickets are natural numbers.  Nat \cup {MaxNat+1} *is* Nat; the      *)
(* union is written explicitly only because TLC replaces Nat by the finite  *)
(* set 0..MaxNat, while the state constraint O2 lets a scan that saw the    *)
(* ticket MaxNat write the ticket MaxNat+1 one last time before the state   *)
(* is dropped.                                                              *)
(***************************************************************************)
TypeOK == /\ V3 \in [Procs -> Nat \cup {MaxNat + 1}]
          /\ V1 \in [Procs -> BOOLEAN]
          /\ V5 \in [Procs -> {"ncs", "e1", "e2", "e3", "e4",
                               "w1", "w2", "cs", "exit"}]
          /\ V7 \in [Procs -> SUBSET Procs]
          /\ V2 \in [Procs -> Nat]
          /\ V4 \in [Procs -> Procs]
          /\ V6 \in [Procs -> Nat \cup {-1}]

MutualExclusion == \A i, j \in Procs :
                     (i # j) => ~ (V5[i] = "cs" /\ V5[j] = "cs")

-----------------------------------------------------------------------------
(***************************************************************************)
(* The inductive invariant.  IInv(i) states what process i knows about the  *)
(* other processes.  The three interesting conjuncts are the last ones.     *)
(*                                                                          *)
(*  - While i is waiting for the peer V4[i], that peer cannot be in the     *)
(*    middle of a scan that started before i settled its own ticket,        *)
(*    because i left w1 only after seeing the peer's flag lowered.  Hence   *)
(*    a peer that is scanning has either still to read i, or has already    *)
(*    read i's (settled) ticket into its own maximum.                       *)
(*                                                                          *)
(*  - Consequently, if that peer has since written a new ticket -- which is *)
(*    exactly what a change between two successive reads reveals -- its new *)
(*    ticket exceeds i's, i.e. Before(i, V4[i]) holds.                      *)
(*                                                                          *)
(*  - Every peer that i has already dismissed is therefore behind i: it     *)
(*    either has to (re)start its scan, is scanning and will see i's        *)
(*    ticket, or has settled a ticket that follows i's in the               *)
(*    <<ticket, identifier>> order.                                         *)
(***************************************************************************)
IInv(i) ==
  /\ V1[i] <=> (V5[i] \in {"e2", "e3", "e4"})
  /\ (V5[i] \in {"e4", "w1", "w2", "cs"}) => (V3[i] # 0)
  /\ (V5[i] \in {"e2", "e3"}) => (V7[i] \subseteq (Procs \ {i}))
  /\ (V5[i] = "e3") => (V7[i] = {})
  /\ (V5[i] \in {"w1", "w2", "cs"}) =>
        V7[i] \subseteq (IF V3[i] = 1 THEN {j \in Procs : j < i}
                                      ELSE Procs \ {i})
  /\ (V5[i] = "cs") => (V7[i] = {})
  /\ (V5[i] = "w2") => (V4[i] \in V7[i])
  /\ (V5[i] = "w2") =>
        /\ (V5[V4[i]] = "e2") => (i \in V7[V4[i]] \/ V2[V4[i]] >= V3[i])
        /\ (V5[V4[i]] = "e3") => (V2[V4[i]] >= V3[i])
  /\ (V5[i] = "w2" /\ V6[i] # -1 /\ V6[i] # V3[V4[i]]) =>
        ((V5[V4[i]] \in {"e4", "w1", "w2", "cs"}) => Before(i, V4[i]))
  /\ (V5[i] \in {"w1", "w2", "cs"}) =>
        \A j \in Procs \ {i} :
           (/\ j \notin V7[i]
            /\ (V3[i] # 1 \/ j < i)) =>
              \/ V5[j] \in {"ncs", "e1", "exit"}
              \/ /\ V5[j] = "e2"
                 /\ (i \in V7[j] \/ V2[j] >= V3[i])
              \/ /\ V5[j] = "e3"
                 /\ V2[j] >= V3[i]
              \/ /\ V5[j] \in {"e4", "w1", "w2", "cs"}
                 /\ Before(i, j)

Inv == TypeOK /\ \A i \in Procs : IInv(i)

-----------------------------------------------------------------------------

Trying(i) == V5[i] \in {"e1", "e2", "e3", "e4", "w1", "w2"}

DeadlockFree == (\E i \in Procs : Trying(i)) ~> (\E i \in Procs : V5[i] = "cs")

StarvationFree == \A i \in Procs : Trying(i) ~> (V5[i] = "cs")

-----------------------------------------------------------------------------
(***************************************************************************)
(* Bounds used for model checking.  O2 keeps the tickets inside the checker *)
(* domain; O1 does the same for the maxima computed by the scans.           *)
(***************************************************************************)
O1 == \A i \in Procs : V2[i] \leq MaxNat

O2 == \A i \in Procs : V3[i] \leq MaxNat

=============================================================================
