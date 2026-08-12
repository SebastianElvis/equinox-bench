---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* Moses-Patkin Boulangerie mutual exclusion for N processes.  The         *)
(* algorithm is Lamport's Bakery algorithm implemented over safe (not      *)
(* atomically written) registers: a write to the ticket register num[i]   *)
(* is modeled as a sequence of steps that may pass through arbitrary      *)
(* intermediate values before settling on the final value.  Because a     *)
(* reader may therefore observe a value in flux, a process waiting on a   *)
(* peer whose "choosing" flag is already clear reads that peer's ticket   *)
(* twice; if the two reads disagree it dismisses the peer instead of      *)
(* trusting the (possibly stale/garbage) value.                          *)
(*                                                                         *)
(* Variable roles (the "bakery meanings"):                                *)
(*   V1 - num   : each process' ticket number                             *)
(*   V2 - max   : locally computed maximum ticket seen while choosing     *)
(*   V3 - flag  : each process' choosing flag                             *)
(*   V4 - unchecked : peers still to be examined during the wait phase    *)
(*   V5 - pc    : control location                                        *)
(*   V6 - prev  : last ticket observed for the peer currently being       *)
(*                waited on, or -1 before the first observation           *)
(*   V7 - cur   : the peer currently selected during the wait phase       *)
(***************************************************************************)
EXTENDS Integers, FiniteSets

CONSTANTS N, MaxNat

ASSUME N \in Nat /\ N > 0
ASSUME MaxNat \in Nat

\* Substituted for the built-in Nat by configurations so that TLC can
\* evaluate expressions such as [Procs -> Nat] without an infinite domain.
\* State constraints O1/O2 do the real work of bounding reachable ticket
\* values to MaxNat; this override only needs enough head-room to type the
\* transient (about to be pruned) states that briefly exceed MaxNat.
NatOverride == 0..(2 * MaxNat + 2)

Procs == 1..N
ProcSet == Procs

PCStates == {"ncs", "e1", "e2", "e3", "e4", "w1", "w2", "cs", "exit"}

VARIABLES V1, V2, V3, V4, V5, V6, V7

vars == <<V1, V2, V3, V4, V5, V6, V7>>

MaxSet(S) == IF S = {} THEN 0 ELSE CHOOSE m \in S : \A x \in S : x <= m

----------------------------------------------------------------------------
TypeOK ==
  /\ V1 \in [Procs -> Nat]
  /\ V2 \in [Procs -> Nat]
  /\ V3 \in [Procs -> BOOLEAN]
  /\ V4 \in [Procs -> SUBSET Procs]
  /\ V5 \in [Procs -> PCStates]
  /\ V6 \in [Procs -> ({-1} \cup Nat)]
  /\ V7 \in [Procs -> (Procs \cup {0})]

Init ==
  /\ V1 = [q \in Procs |-> 0]
  /\ V2 = [q \in Procs |-> 0]
  /\ V3 = [q \in Procs |-> FALSE]
  /\ V4 = [q \in Procs |-> {}]
  /\ V5 = [q \in Procs |-> "ncs"]
  /\ V6 = [q \in Procs |-> -1]
  /\ V7 = [q \in Procs |-> 0]

----------------------------------------------------------------------------
\* Begin entry: leave the noncritical section.
ncs(self) ==
  /\ V5[self] = "ncs"
  /\ V5' = [V5 EXCEPT ![self] = "e1"]
  /\ UNCHANGED <<V1, V2, V3, V4, V6, V7>>

\* Settle the choosing flag.
e1(self) ==
  /\ V5[self] = "e1"
  /\ V3' = [V3 EXCEPT ![self] = TRUE]
  /\ V5' = [V5 EXCEPT ![self] = "e2"]
  /\ UNCHANGED <<V1, V2, V4, V6, V7>>

\* Scan for the maximum ticket among every other process.
e2(self) ==
  /\ V5[self] = "e2"
  /\ V2' = [V2 EXCEPT ![self] = MaxSet({V1[q] : q \in Procs \ {self}})]
  /\ V5' = [V5 EXCEPT ![self] = "e3"]
  /\ UNCHANGED <<V1, V3, V4, V6, V7>>

\* Arbitrary intermediate writes to the ticket register before it settles
\* on V2[self] + 1 (the safe-register write of num[self]).
e3(self) ==
  /\ V5[self] = "e3"
  /\ \/ /\ V1' = [V1 EXCEPT ![self] = V2[self] + 1]
        /\ V5' = [V5 EXCEPT ![self] = "e4"]
     \/ /\ \E v \in 0..MaxNat : V1' = [V1 EXCEPT ![self] = v]
        /\ V5' = V5
  /\ UNCHANGED <<V2, V3, V4, V6, V7>>

\* Settle the choosing flag false and initialize the set of peers to be
\* examined: only smaller ids are relevant when self's ticket is 1.
e4(self) ==
  /\ V5[self] = "e4"
  /\ V3' = [V3 EXCEPT ![self] = FALSE]
  /\ V4' = [V4 EXCEPT ![self] = IF V1[self] = 1
                                  THEN {q \in Procs : q < self}
                                  ELSE Procs \ {self}]
  /\ V5' = [V5 EXCEPT ![self] = "w1"]
  /\ UNCHANGED <<V1, V2, V6, V7>>

\* Select a peer still to be examined and wait for its choosing flag to
\* clear; reset the last-observed-ticket memory.  An empty peer set enters
\* the critical section directly.
w1(self) ==
  /\ V5[self] = "w1"
  /\ IF V4[self] = {}
       THEN /\ V5' = [V5 EXCEPT ![self] = "cs"]
            /\ UNCHANGED <<V1, V2, V3, V4, V6, V7>>
       ELSE /\ \E i \in V4[self] :
                 /\ ~V3[i]
                 /\ V7' = [V7 EXCEPT ![self] = i]
            /\ V6' = [V6 EXCEPT ![self] = -1]
            /\ V5' = [V5 EXCEPT ![self] = "w2"]
            /\ UNCHANGED <<V1, V2, V3, V4>>

\* Dismiss the selected peer if its ticket is zero, self has lexicographic
\* priority, or two successive reads of its ticket disagree (the
\* Boulangerie safe-register argument).  Otherwise remember the current
\* reading and reread.
w2(self) ==
  /\ V5[self] = "w2"
  /\ LET i == V7[self]
         v == V1[i]
         dismiss == \/ v = 0
                    \/ V1[self] < v
                    \/ (V1[self] = v /\ self < i)
                    \/ (V6[self] # -1 /\ V6[self] # v)
     IN \/ /\ dismiss
           /\ V4' = [V4 EXCEPT ![self] = V4[self] \ {i}]
           /\ V5' = [V5 EXCEPT ![self] = "w1"]
           /\ UNCHANGED <<V1, V2, V3, V6, V7>>
        \/ /\ ~dismiss
           /\ V6' = [V6 EXCEPT ![self] = v]
           /\ UNCHANGED <<V1, V2, V3, V4, V5, V7>>

cs(self) ==
  /\ V5[self] = "cs"
  /\ V5' = [V5 EXCEPT ![self] = "exit"]
  /\ UNCHANGED <<V1, V2, V3, V4, V6, V7>>

\* Arbitrary intermediate writes to the ticket register before it settles
\* on zero (the safe-register write of num[self] on exit).
exit(self) ==
  /\ V5[self] = "exit"
  /\ \/ /\ V1' = [V1 EXCEPT ![self] = 0]
        /\ V5' = [V5 EXCEPT ![self] = "ncs"]
     \/ /\ \E v \in 0..MaxNat : V1' = [V1 EXCEPT ![self] = v]
        /\ V5' = V5
  /\ UNCHANGED <<V2, V3, V4, V6, V7>>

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

Spec == Init /\ [][Next]_vars /\ \A self \in Procs : WF_vars(V5[self] # "ncs" /\ p(self))

----------------------------------------------------------------------------
\* Safety.

MutualExclusion ==
  \A i, j \in Procs : (i # j /\ V5[i] = "cs" /\ V5[j] = "cs") => FALSE

\* Trying region: from the moment a process leaves the noncritical section
\* until it enters (or has entered) the critical section.
Trying(i) == V5[i] \in {"e1", "e2", "e3", "e4", "w1", "w2"}

\* Before(i, j) holds when j cannot presently overtake i: either j has not
\* yet chosen its own ticket, i is still on j's list of peers to examine,
\* or the ticket order already gives i priority over j.
Before(i, j) ==
  \/ V5[j] \in {"ncs", "e1", "e2", "e3", "e4"}
  \/ i \in V4[j]
  \/ (V1[i] # 0 /\ V1[j] # 0 /\ (V1[i] < V1[j] \/ (V1[i] = V1[j] /\ i < j)))

IInv == \A i, j \in Procs : (i # j /\ V5[i] \in {"cs", "exit"}) => Before(i, j)

Inv == TypeOK /\ IInv

----------------------------------------------------------------------------
\* Progress.

DeadlockFree ==
  \A self \in Procs : (V5[self] # "ncs") ~> (\E j \in Procs : V5[j] = "cs")

StarvationFree ==
  \A self \in Procs : (V5[self] # "ncs") ~> (V5[self] = "cs")

----------------------------------------------------------------------------
\* State constraints bounding tickets for finite checking.

O1 == \A q \in Procs : V1[q] <= MaxNat

O2 == \A q \in Procs : V2[q] <= MaxNat /\ V6[q] <= MaxNat

=============================================================================
