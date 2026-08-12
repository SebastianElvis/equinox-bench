-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* The Moses-Patkin "Boulangerie" mutual-exclusion algorithm for N          *)
(* processes, written directly in TLA+ in the style of a PlusCal            *)
(* translation.  The examination of the peers is sequentialized: a process  *)
(* looks at one peer at a time.                                             *)
(*                                                                          *)
(* The shared registers are *safe*: a read that overlaps a write may return  *)
(* an arbitrary value.  This is modelled by letting a write first store an   *)
(* arbitrary number in the register an arbitrary (finite) number of times    *)
(* before storing the value that is really being written.  Because of that,  *)
(* a waiting process may also dismiss a peer whenever two successive reads   *)
(* of that peer's ticket return different values -- the extra rule that      *)
(* distinguishes the Boulangerie from the plain Bakery algorithm.            *)
(*                                                                          *)
(* The state components are the usual bakery ones:                          *)
(*                                                                          *)
(*    V3  the tickets (num)         V1  the choosing flags (flag)           *)
(*    V5  the control state (pc)    V7  the peers still to be examined      *)
(*    V2  the maximum seen so far   V4  the peer currently examined         *)
(*    V6  the ticket of that peer read last, or -1 before the first read    *)
(*                                                                          *)
(* MaxNat is the bound used to make the checker's domain finite: Nat is      *)
(* overridden by NatOverride and O2 is used as a state constraint.           *)
(***************************************************************************)
EXTENDS Integers

CONSTANTS N,        (* the number of processes                             *)
          MaxNat    (* the bound on tickets used for model checking        *)

Procs == 1 .. N

(***************************************************************************)
(* The finite domain that replaces Nat when model checking, together with   *)
(* the state constraint that bounds the tickets.                            *)
(***************************************************************************)
NatOverride == 0 .. MaxNat

(***************************************************************************)
(* The lexicographical order on <<ticket, process>> pairs.                  *)
(***************************************************************************)
a \prec b == \/ a[1] < b[1]
             \/ /\ a[1] = b[1]
                /\ a[2] < b[2]

VARIABLES V3,       (* V3[i] : the ticket of process i, 0 when it has none  *)
          V1,       (* V1[i] : TRUE while process i is choosing a ticket    *)
          V5,       (* V5[i] : the control location of process i            *)
          V7,       (* V7[i] : the peers process i still has to look at     *)
          V2,       (* V2[i] : the largest ticket process i has seen        *)
          V4,       (* V4[i] : the peer process i is waiting for            *)
          V6        (* V6[i] : that peer's ticket as read last, -1 if none  *)

O1 == << V3, V1, V5, V7, V2, V4, V6 >>

ProcSet == (Procs)

Init == (* Global variables *)
        /\ V3 = [i \in Procs |-> 0]
        /\ V1 = [i \in Procs |-> FALSE]
        (* Local variables of the processes *)
        /\ V7 = [self \in Procs |-> {}]
        /\ V2 = [self \in Procs |-> 0]
        /\ V4 = [self \in Procs |-> 1]
        /\ V6 = [self \in Procs |-> -1]
        /\ V5 = [self \in ProcSet |-> "ncs"]

(***************************************************************************)
(* The noncritical section.  A process need not ever leave it, which is why *)
(* the fairness requirement below is weakened at this control point.        *)
(***************************************************************************)
ncs(self) == /\ V5[self] = "ncs"
             /\ TRUE
             /\ V5' = [V5 EXCEPT ![self] = "e1"]
             /\ UNCHANGED << V3, V1, V7, V2, V4, V6 >>

(***************************************************************************)
(* Setting the choosing flag.  Since the flag is a safe register, the write  *)
(* may be observed to change the flag arbitrarily often before it settles.   *)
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
(* Reading the tickets of all the other processes, one at a time, keeping   *)
(* the maximum.                                                             *)
(***************************************************************************)
e2(self) == /\ V5[self] = "e2"
            /\ IF V7[self] # {}
                  THEN /\ \E i \in V7[self]:
                            /\ V7' = [V7 EXCEPT ![self] = V7[self] \ {i}]
                            /\ IF V3[i] > V2[self]
                                  THEN V2' = [V2 EXCEPT ![self] = V3[i]]
                                  ELSE V2' = V2
                       /\ V5' = [V5 EXCEPT ![self] = "e2"]
                  ELSE /\ V5' = [V5 EXCEPT ![self] = "e3"]
                       /\ UNCHANGED << V7, V2 >>
            /\ UNCHANGED << V3, V1, V4, V6 >>

(***************************************************************************)
(* Writing the new ticket, which is one more than the maximum seen.  The    *)
(* ticket register is safe, so arbitrary values may be observed before the  *)
(* write settles.                                                           *)
(***************************************************************************)
e3(self) == /\ V5[self] = "e3"
            /\ \/ /\ \E k \in Nat: V3' = [V3 EXCEPT ![self] = k]
                  /\ V5' = [V5 EXCEPT ![self] = "e3"]
               \/ /\ V3' = [V3 EXCEPT ![self] = V2[self] + 1]
                  /\ V5' = [V5 EXCEPT ![self] = "e4"]
            /\ UNCHANGED << V1, V7, V2, V4, V6 >>

(***************************************************************************)
(* Clearing the choosing flag and computing the set of peers that have to   *)
(* be examined.  A process holding the ticket 1 only has to look at the     *)
(* processes with a smaller identifier.                                     *)
(***************************************************************************)
e4(self) == /\ V5[self] = "e4"
            /\ \/ /\ V1' = [V1 EXCEPT ![self] = ~V1[self]]
                  /\ V5' = [V5 EXCEPT ![self] = "e4"]
                  /\ UNCHANGED V7
               \/ /\ V1' = [V1 EXCEPT ![self] = FALSE]
                  /\ V7' = [V7 EXCEPT ![self] =
                              IF V3[self] = 1 THEN {j \in Procs : j < self}
                                              ELSE Procs \ {self}]
                  /\ V5' = [V5 EXCEPT ![self] = "w1"]
            /\ UNCHANGED << V3, V2, V4, V6 >>

(***************************************************************************)
(* Choosing the next peer to examine, waiting until it is not choosing and  *)
(* forgetting the ticket read for the previous peer.  When no peer is left, *)
(* the process enters its critical section.                                 *)
(***************************************************************************)
w1(self) == /\ V5[self] = "w1"
            /\ IF V7[self] # {}
                  THEN /\ \E i \in V7[self]:
                            /\ ~ V1[i]
                            /\ V4' = [V4 EXCEPT ![self] = i]
                       /\ V6' = [V6 EXCEPT ![self] = -1]
                       /\ V5' = [V5 EXCEPT ![self] = "w2"]
                  ELSE /\ V5' = [V5 EXCEPT ![self] = "cs"]
                       /\ UNCHANGED << V4, V6 >>
            /\ UNCHANGED << V3, V1, V7, V2 >>

(***************************************************************************)
(* Examining the peer V4[self].  It can be dismissed if it holds no ticket, *)
(* if this process has the lexicographical priority, or if two successive   *)
(* reads of its ticket returned different values -- in that case the peer   *)
(* was writing its ticket, hence it started choosing it after this process  *)
(* had written its own one.  Otherwise the ticket read is remembered and    *)
(* the peer is read again.                                                  *)
(***************************************************************************)
w2(self) == /\ V5[self] = "w2"
            /\ \/ /\ \/ V3[V4[self]] = 0
                     \/ << V3[self], self >> \prec << V3[V4[self]], V4[self] >>
                     \/ /\ V6[self] # V3[V4[self]]
                        /\ V6[self] # -1
                  /\ V7' = [V7 EXCEPT ![self] = V7[self] \ {V4[self]}]
                  /\ V5' = [V5 EXCEPT ![self] = "w1"]
                  /\ UNCHANGED V6
               \/ /\ V6' = [V6 EXCEPT ![self] = V3[V4[self]]]
                  /\ V5' = [V5 EXCEPT ![self] = "w2"]
                  /\ UNCHANGED V7
            /\ UNCHANGED << V3, V1, V2, V4 >>

(***************************************************************************)
(* The critical section.                                                    *)
(***************************************************************************)
cs(self) == /\ V5[self] = "cs"
            /\ TRUE
            /\ V5' = [V5 EXCEPT ![self] = "exit"]
            /\ UNCHANGED << V3, V1, V7, V2, V4, V6 >>

(***************************************************************************)
(* Giving up the ticket, again through a safe register.                     *)
(***************************************************************************)
exit(self) == /\ V5[self] = "exit"
              /\ \/ /\ \E k \in Nat: V3' = [V3 EXCEPT ![self] = k]
                    /\ V5' = [V5 EXCEPT ![self] = "exit"]
                 \/ /\ V3' = [V3 EXCEPT ![self] = 0]
                    /\ V5' = [V5 EXCEPT ![self] = "ncs"]
              /\ UNCHANGED << V1, V7, V2, V4, V6 >>

p(self) == \/ ncs(self) \/ e1(self) \/ e2(self) \/ e3(self) \/ e4(self)
           \/ w1(self)  \/ w2(self) \/ cs(self) \/ exit(self)

Next == (\E self \in Procs: p(self))

(***************************************************************************)
(* Every process is weakly fair, except that it need never leave its        *)
(* noncritical section.                                                     *)
(***************************************************************************)
Spec == /\ Init
        /\ [][Next]_O1
        /\ \A self \in Procs : WF_O1((V5[self] # "ncs") /\ p(self))

-----------------------------------------------------------------------------
(***************************************************************************)
(* The type invariant.                                                      *)
(***************************************************************************)
TypeOK == /\ V3 \in [Procs -> Nat]
          /\ V1 \in [Procs -> BOOLEAN]
          /\ V5 \in [Procs -> {"ncs", "e1", "e2", "e3", "e4",
                               "w1", "w2", "cs", "exit"}]
          /\ V7 \in [Procs -> SUBSET Procs]
          /\ V2 \in [Procs -> Nat]
          /\ V4 \in [Procs -> Procs]
          /\ V6 \in [Procs -> Nat \cup {-1}]

(***************************************************************************)
(* Mutual exclusion: no two processes are in their critical sections at the *)
(* same time.                                                               *)
(***************************************************************************)
MutualExclusion == \A i, j \in Procs : (i # j) => ~ /\ V5[i] = "cs"
                                                    /\ V5[j] = "cs"

-----------------------------------------------------------------------------
(***************************************************************************)
(* Before(i, j) asserts that process i holds a ticket and that process j    *)
(* cannot enter its critical section before i does.  Either j has not yet   *)
(* chosen a ticket and will read (or has read) a ticket at least as large   *)
(* as i's one, or it will get the ticket 1 while i holds the ticket 1 and   *)
(* has the smaller identifier, or j already holds a larger ticket -- in     *)
(* which case j must still examine i before entering the critical section.  *)
(***************************************************************************)
Before(i, j) ==
  /\ V3[i] > 0
  /\ \/ V5[j] \in {"ncs", "e1", "exit"}
     \/ /\ V5[j] \in {"e2", "e3"}
        /\ \/ V2[j] >= V3[i]
           \/ /\ V5[j] = "e2"
              /\ i \in V7[j]
           \/ /\ V3[i] = 1
              /\ i < j
     \/ /\ V5[j] \in {"e4", "w1", "w2"}
        /\ << V3[i], i >> \prec << V3[j], j >>
        /\ (V5[j] \in {"w1", "w2"}) => (i \in V7[j])

(***************************************************************************)
(* The part of the inductive invariant that concerns a single process.      *)
(***************************************************************************)
IInv(i) ==
  /\ (V5[i] \in {"ncs", "e1", "e2"}) => (V3[i] = 0)
  /\ (V5[i] \in {"e2", "e3"}) => V1[i]
  /\ (V5[i] \in {"ncs", "w1", "w2", "cs", "exit"}) => ~ V1[i]
  /\ (V5[i] \in {"e4", "w1", "w2", "cs"}) => (V3[i] = V2[i] + 1)
  /\ (V5[i] \in {"ncs", "e1", "e3", "e4"}) => (V7[i] = {})
  /\ (V5[i] \in {"e2", "w1", "w2"}) => (V7[i] \subseteq Procs \ {i})
  /\ (V5[i] \in {"w1", "w2"}) =>
        /\ (V3[i] = 1) => (\A j \in V7[i] : j < i)
        /\ (V5[i] = "w2") => (V4[i] \in V7[i])
  /\ (V5[i] = "cs") => (V7[i] = {})
  /\ (V5[i] \in {"w1", "w2", "cs"}) =>
        \A j \in Procs \ (V7[i] \cup {i}) : Before(i, j)

(***************************************************************************)
(* The invariant that implies mutual exclusion.                             *)
(***************************************************************************)
Inv == /\ TypeOK
       /\ \A i \in Procs : IInv(i)

-----------------------------------------------------------------------------
(***************************************************************************)
(* Liveness.                                                                *)
(***************************************************************************)
Trying(i) == V5[i] \in {"e1", "e2", "e3", "e4", "w1", "w2"}

DeadlockFree == (\E i \in Procs : Trying(i)) ~> (\E i \in Procs : V5[i] = "cs")

StarvationFree == \A i \in Procs : Trying(i) ~> (V5[i] = "cs")

-----------------------------------------------------------------------------
(***************************************************************************)
(* The state constraint that bounds the tickets when model checking.  A     *)
(* process takes the ticket V2[self] + 1, where V2[self] is a ticket it has *)
(* read, so keeping every ticket below MaxNat keeps every value that TLC    *)
(* computes inside the domain NatOverride = 0 .. MaxNat, and hence keeps    *)
(* TypeOK true of every state that TLC generates.                           *)
(***************************************************************************)
O2 == \A i \in Procs : V3[i] < MaxNat
=============================================================================
