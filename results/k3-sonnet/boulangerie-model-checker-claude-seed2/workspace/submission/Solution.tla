---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* Moses-Patkin Boulangerie mutual-exclusion algorithm.                    *)
(*                                                                          *)
(* This is the Bakery mutual-exclusion algorithm formalised over safe      *)
(* (non-atomic) registers.  Instead of reading every peer's ticket in a    *)
(* single atomic step, a process sequentially examines its peers one at a  *)
(* time, and instead of trusting a single read of a peer's ticket it       *)
(* records a previous observation and rereads, dismissing a peer once its  *)
(* ticket is provably irrelevant (zero, dominated by lexicographic         *)
(* priority, or caught changing between two successive reads -- the        *)
(* Boulangerie safe-register argument).  Ticket registers are written with *)
(* arbitrary intermediate ("junk") values before finally settling, which   *)
(* models the safe-register semantics of the write.                       *)
(*                                                                          *)
(* Variable roles (all indexed by process id):                            *)
(*   V1 - control state (pc)                                              *)
(*   V2 - running maximum ticket seen while choosing a new ticket         *)
(*   V3 - "choosing" flag                                                 *)
(*   V4 - ticket register (the safe register)                             *)
(*   V5 - set of peers not yet examined in the current scan               *)
(*   V6 - previously observed ticket of the peer currently being waited   *)
(*        on, or -1 before the first observation                         *)
(*   V7 - the peer currently selected for examination                     *)
(***************************************************************************)
EXTENDS Integers, FiniteSets

CONSTANTS N, MaxNat

ASSUME N \in Nat \ {0}
ASSUME MaxNat \in Nat \ {0}

Procs == 1..N
ProcSet == Procs

\* Finite domains used to keep TLC's state space finite.
O1 == 0..MaxNat                    \* generic bounded-nat domain
NatOverride == O1                  \* substituted for Nat via Solution.cfg
O2 == 1..MaxNat                    \* legal range for a freshly chosen ticket

VARIABLES V1, V2, V3, V4, V5, V6, V7

vars == <<V1, V2, V3, V4, V5, V6, V7>>

PCStates == {"ncs", "e1", "e2", "e3", "e4", "w1", "w2", "cs", "exit"}

TypeOK ==
  /\ V1 \in [Procs -> PCStates]
  /\ V2 \in [Procs -> Nat]
  /\ V3 \in [Procs -> BOOLEAN]
  /\ V4 \in [Procs -> Nat]
  /\ V5 \in [Procs -> SUBSET Procs]
  /\ V6 \in [Procs -> Nat \cup {-1}]
  /\ V7 \in [Procs -> Procs]

Init ==
  /\ V1 = [i \in Procs |-> "ncs"]
  /\ V2 = [i \in Procs |-> 0]
  /\ V3 = [i \in Procs |-> FALSE]
  /\ V4 = [i \in Procs |-> 0]
  /\ V5 = [i \in Procs |-> {}]
  /\ V6 = [i \in Procs |-> -1]
  /\ V7 = [i \in Procs |-> i]

-----------------------------------------------------------------------------
\* Begin entry: settle the choosing flag and prepare to scan every peer for
\* the maximum outstanding ticket.

ncs(self) ==
  /\ V1[self] = "ncs"
  /\ V1' = [V1 EXCEPT ![self] = "e1"]
  /\ V3' = [V3 EXCEPT ![self] = TRUE]
  /\ V2' = [V2 EXCEPT ![self] = 0]
  /\ V5' = [V5 EXCEPT ![self] = Procs \ {self}]
  /\ UNCHANGED <<V4, V6, V7>>

\* e1 selects the next unexamined peer (or, once none remain, moves on to
\* choose the ticket); e2 reads that peer's ticket and folds it into the
\* running maximum.

e1(self) ==
  /\ V1[self] = "e1"
  /\ \/ /\ V5[self] = {}
        /\ V1' = [V1 EXCEPT ![self] = "e3"]
        /\ UNCHANGED <<V2, V3, V4, V5, V6, V7>>
     \/ \E j \in V5[self] :
          /\ V7' = [V7 EXCEPT ![self] = j]
          /\ V1' = [V1 EXCEPT ![self] = "e2"]
          /\ UNCHANGED <<V2, V3, V4, V5, V6>>

e2(self) ==
  /\ V1[self] = "e2"
  /\ LET j == V7[self] IN
       /\ V2' = [V2 EXCEPT ![self] = IF V4[j] > V2[self] THEN V4[j] ELSE V2[self]]
       /\ V5' = [V5 EXCEPT ![self] = V5[self] \ {j}]
  /\ V1' = [V1 EXCEPT ![self] = "e1"]
  /\ UNCHANGED <<V3, V4, V6, V7>>

\* e3 models a safe-register write to the ticket: any number of arbitrary
\* intermediate values may be observed before the write settles on the
\* final value V2 + 1.  MaxNat (through O2) bounds the settled ticket so
\* that the checker's state space stays finite.

E3Junk(self) ==
  /\ V1[self] = "e3"
  /\ \E v \in Nat : V4' = [V4 EXCEPT ![self] = v]
  /\ V1' = [V1 EXCEPT ![self] = "e3"]
  /\ UNCHANGED <<V2, V3, V5, V6, V7>>

E3Settle(self) ==
  /\ V1[self] = "e3"
  /\ (V2[self] + 1) \in O2
  /\ V4' = [V4 EXCEPT ![self] = V2[self] + 1]
  /\ V1' = [V1 EXCEPT ![self] = "e4"]
  /\ UNCHANGED <<V2, V3, V5, V6, V7>>

e3(self) == E3Junk(self) \/ E3Settle(self)

\* e4 settles the choosing flag false and initialises the set of peers to
\* be examined while waiting: only smaller ids when the ticket is 1,
\* otherwise every peer.

e4(self) ==
  /\ V1[self] = "e4"
  /\ V3' = [V3 EXCEPT ![self] = FALSE]
  /\ V5' = [V5 EXCEPT ![self] =
              IF V4[self] = 1 THEN {j \in Procs : j < self} ELSE Procs \ {self}]
  /\ V1' = [V1 EXCEPT ![self] = "w1"]
  /\ UNCHANGED <<V2, V4, V6, V7>>

\* w1 selects the next peer to wait on (once none remain, entry is done and
\* the process may enter the critical section); the wait for the peer's
\* choosing flag to clear is expressed as an enabling condition, and V6 is
\* reset before the peer's ticket is examined afresh.

w1(self) ==
  /\ V1[self] = "w1"
  /\ \/ /\ V5[self] = {}
        /\ V1' = [V1 EXCEPT ![self] = "cs"]
        /\ UNCHANGED <<V2, V3, V4, V5, V6, V7>>
     \/ \E j \in V5[self] :
          /\ V3[j] = FALSE
          /\ V7' = [V7 EXCEPT ![self] = j]
          /\ V6' = [V6 EXCEPT ![self] = -1]
          /\ V1' = [V1 EXCEPT ![self] = "w2"]
          /\ UNCHANGED <<V2, V3, V4, V5>>

\* w2 dismisses the selected peer once its ticket is zero, self has
\* lexicographic priority over it, or two successive reads of its ticket
\* disagree (the Boulangerie safe-register argument); otherwise the current
\* reading is remembered in V6 and the peer is reread.

w2(self) ==
  /\ V1[self] = "w2"
  /\ LET j == V7[self]
         cur == V4[j]
         Dismiss == \/ cur = 0
                     \/ V4[self] < cur
                     \/ (V4[self] = cur /\ self < j)
                     \/ (V6[self] # -1 /\ V6[self] # cur)
     IN
       \/ /\ Dismiss
          /\ V5' = [V5 EXCEPT ![self] = V5[self] \ {j}]
          /\ V6' = [V6 EXCEPT ![self] = -1]
          /\ V1' = [V1 EXCEPT ![self] = "w1"]
          /\ UNCHANGED <<V2, V3, V4, V7>>
       \/ /\ ~Dismiss
          /\ V6' = [V6 EXCEPT ![self] = cur]
          /\ UNCHANGED <<V1, V2, V3, V4, V5, V7>>

cs(self) ==
  /\ V1[self] = "cs"
  /\ V1' = [V1 EXCEPT ![self] = "exit"]
  /\ UNCHANGED <<V2, V3, V4, V5, V6, V7>>

\* exit models a safe-register write resetting the ticket to zero, again
\* permitting arbitrary intermediate values before it settles.

ExitJunk(self) ==
  /\ V1[self] = "exit"
  /\ \E v \in Nat : V4' = [V4 EXCEPT ![self] = v]
  /\ V1' = [V1 EXCEPT ![self] = "exit"]
  /\ UNCHANGED <<V2, V3, V5, V6, V7>>

ExitSettle(self) ==
  /\ V1[self] = "exit"
  /\ V4' = [V4 EXCEPT ![self] = 0]
  /\ V1' = [V1 EXCEPT ![self] = "ncs"]
  /\ UNCHANGED <<V2, V3, V5, V6, V7>>

exit(self) == ExitJunk(self) \/ ExitSettle(self)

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

\* Weak fairness applies to the whole combined action p(self) whenever the
\* process is outside the noncritical section.  The arbitrary junk writes
\* permitted by safe registers (E3Junk/ExitJunk) are excluded from the
\* fairness requirement -- only finitely many junk writes may precede a
\* settling write, never infinitely many -- so fairness is stated over the
\* settling sub-actions in place of the full e3/exit actions.
Fairness ==
  \A self \in Procs :
    WF_vars(e1(self) \/ e2(self) \/ E3Settle(self) \/ e4(self)
               \/ w1(self) \/ w2(self) \/ cs(self) \/ ExitSettle(self))

Spec == Init /\ [][Next]_vars /\ Fairness

-----------------------------------------------------------------------------
\* Properties

MutualExclusion ==
  \A i, j \in Procs : (V1[i] = "cs" /\ V1[j] = "cs") => i = j

\* i has priority over j: i already holds a settled ticket and either j is in
\* a phase where its ticket is not meaningfully in contention -- j has not
\* yet settled one of its own (so any ticket value it may currently show is
\* either zero or a transient, not-yet-final safe-register value), or j has
\* already left the critical section and is erasing its ticket (again a
\* transient safe-register value on its way to zero) -- or else i's
\* (ticket, id) pair lexicographically precedes j's settled ticket.
Before(i, j) ==
  /\ V1[i] \notin {"ncs", "e1", "e2", "e3"}
  /\ \/ V1[j] \in {"ncs", "e1", "e2", "e3", "exit"}
     \/ V4[j] = 0
     \/ V4[i] < V4[j]
     \/ (V4[i] = V4[j] /\ i < j)

IInv ==
  /\ \A i \in Procs : (V1[i] \in {"ncs", "e1", "e2"}) => V4[i] = 0
  /\ \A i \in Procs : (V1[i] \in {"e4", "w1", "w2", "cs"}) => V4[i] > 0
  /\ \A i \in Procs : V3[i] = (V1[i] \in {"e1", "e2", "e3", "e4"})
  /\ \A i \in Procs : V5[i] \subseteq Procs \ {i}
  /\ \A i \in Procs : (V1[i] = "cs") => (\A j \in Procs \ {i} : Before(i, j))

Inv == TypeOK /\ IInv

Trying(i) == V1[i] \in {"e1", "e2", "e3", "e4", "w1", "w2"}

DeadlockFree ==
  \A i \in Procs : Trying(i) ~> (\E j \in Procs : V1[j] = "cs")

StarvationFree ==
  \A i \in Procs : Trying(i) ~> (V1[i] = "cs")

=============================================================================
