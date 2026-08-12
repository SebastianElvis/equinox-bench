---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* Bosco: the one-step asynchronous Byzantine consensus core.              *)
(*                                                                         *)
(* There are N processes, the Byzantine threshold is T, and exactly F      *)
(* faulty processes are modelled (N > 3*T and 0 <= F <= T).  Processes     *)
(* 1 .. N-F are correct, processes N-F+1 .. N are faulty.  A faulty        *)
(* process has no local state at all: it is represented entirely by the    *)
(* arbitrary, possibly conflicting, votes that a correct process may       *)
(* receive from it.  A correct sender cannot equivocate.                   *)
(*                                                                         *)
(* The observable variables are                                            *)
(*                                                                         *)
(*   V1 - the control location of every correct process,                   *)
(*   V2 - the grow-only set of votes received by every correct process,    *)
(*   V3 - the set of votes sent by the correct processes.                  *)
(*                                                                         *)
(* A vote is a pair <<sender, value>> with value in {0, 1}; thresholds     *)
(* always count distinct senders.  A process step consists of a receive    *)
(* action followed by at most one local transition, so the guards of the   *)
(* local transitions speak about the newly received votes V2'[self].       *)
(*                                                                         *)
(* No fairness is imposed: this is a safety-focused finite model.          *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS N,          \* number of processes
          T,          \* Byzantine threshold
          F           \* number of modelled faulty processes

ASSUME N > 3 * T /\ 0 <= F /\ F <= T

Values  == {0, 1}                 \* the values a vote may carry
Proc    == 1 .. N                 \* all processes
Corr    == 1 .. (N - F)           \* the correct processes
Faulty  == (N - F + 1) .. N       \* the faulty processes
Msgs    == Proc \X Values         \* all conceivable votes

(***************************************************************************)
(* The control locations of a correct process:                             *)
(*                                                                         *)
(*   "V0"/"V1" - proposed 0 / 1, nothing broadcast yet,                    *)
(*   "S0"/"S1" - broadcast a vote for 0 / 1, waiting,                      *)
(*   "D0"/"D1" - decided 0 / 1 in one step,                                *)
(*   "U0"/"U1" - invoked the underlying consensus with 0 / 1.              *)
(***************************************************************************)
Loc == {"V0", "V1", "S0", "S1", "D0", "D1", "U0", "U1"}

VARIABLES V1,   \* V1[i] : the control location of the correct process i
          V2,   \* V2[i] : the votes received by the correct process i
          V3    \* the votes sent by the correct processes

vars == << V1, V2, V3 >>

(***************************************************************************)
(* Counting.  Thresholds count distinct senders, so an equivocating faulty *)
(* sender still counts once per value, but only once in the total number   *)
(* of senders a process has heard from.                                    *)
(***************************************************************************)
Senders(msgs)       == { p \in Proc : \E w \in Values : <<p, w>> \in msgs }
Supporters(msgs, v) == { p \in Proc : <<p, v>> \in msgs }
Heard(msgs)         == Cardinality(Senders(msgs))
Support(msgs, v)    == Cardinality(Supporters(msgs, v))

(***************************************************************************)
(* Guards.  QuorumHeard: heard from at least N-T distinct senders.         *)
(* OneStepThreshold: strictly more than (N + 3*T)/2 votes for v.           *)
(* LowThreshold: strictly more than (N - T)/2 votes for v.  Both are       *)
(* multiplied out by 2 so that only integer arithmetic is used.            *)
(***************************************************************************)
QuorumHeard(msgs)          == Heard(msgs) >= N - T
OneStepThreshold(msgs, v)  == 2 * Support(msgs, v) > N + 3 * T
LowThreshold(msgs, v)      == 2 * Support(msgs, v) > N - T
NoOneStep(msgs)            == \A w \in Values : ~ OneStepThreshold(msgs, w)

(***************************************************************************)
(* The type invariant and the initial states: every correct process        *)
(* independently proposes 0 or 1, nothing has been sent or received.       *)
(***************************************************************************)
TypeOK ==
  /\ V1 \in [Corr -> Loc]
  /\ DOMAIN V2 = Corr
  /\ \A i \in Corr : V2[i] \subseteq Msgs
  /\ V3 \subseteq (Corr \X Values)

Init ==
  /\ V1 \in [Corr -> {"V0", "V1"}]
  /\ V2 = [i \in Corr |-> {}]
  /\ V3 = {}

(***************************************************************************)
(* Reception.  The observations of the receiver are replaced by an         *)
(* arbitrary superset of them that is consistent with what the correct     *)
(* processes have sent; the faulty senders may contribute arbitrary votes  *)
(* and may equivocate by supplying both values.                            *)
(***************************************************************************)
Receive(self) ==
  \E m \in SUBSET (V3 \cup (Faulty \X Values)) :
     /\ V2[self] \subseteq m
     /\ V2' = [V2 EXCEPT ![self] = m]

(***************************************************************************)
(* A proposer broadcasts its value and moves to the corresponding sent     *)
(* location.  A correct sender never sends the other value.                *)
(***************************************************************************)
UponV0(self) ==
  /\ V1[self] = "V0"
  /\ V1' = [V1 EXCEPT ![self] = "S0"]
  /\ V3' = V3 \cup { <<self, 0>> }

UponV1(self) ==
  /\ V1[self] = "V1"
  /\ V1' = [V1 EXCEPT ![self] = "S1"]
  /\ V3' = V3 \cup { <<self, 1>> }

(***************************************************************************)
(* One-step decision: having heard from at least N-T senders, a process    *)
(* decides v if strictly more than (N + 3*T)/2 votes support v.            *)
(***************************************************************************)
UponOneStep0(self) ==
  /\ V1[self] \in {"S0", "S1"}
  /\ QuorumHeard(V2'[self])
  /\ OneStepThreshold(V2'[self], 0)
  /\ V1' = [V1 EXCEPT ![self] = "D0"]
  /\ UNCHANGED V3

UponOneStep1(self) ==
  /\ V1[self] \in {"S0", "S1"}
  /\ QuorumHeard(V2'[self])
  /\ OneStepThreshold(V2'[self], 1)
  /\ V1' = [V1 EXCEPT ![self] = "D1"]
  /\ UNCHANGED V3

(***************************************************************************)
(* Underlying consensus.  These transitions are taken only when no one-step*)
(* decision is possible, which gives the one-step decisions priority.      *)
(*                                                                         *)
(* If exactly one value has strictly more than (N - T)/2 support, the      *)
(* underlying consensus is invoked with that value; if both values reach   *)
(* that threshold, it is invoked with the own proposal of the process,     *)
(* which is recorded in its sent location.                                 *)
(***************************************************************************)
UponUnderlying0(self) ==
  /\ V1[self] \in {"S0", "S1"}
  /\ QuorumHeard(V2'[self])
  /\ NoOneStep(V2'[self])
  /\ LowThreshold(V2'[self], 0)
  /\ ~ LowThreshold(V2'[self], 1)
  /\ V1' = [V1 EXCEPT ![self] = "U0"]
  /\ UNCHANGED V3

UponUnderlying1(self) ==
  /\ V1[self] \in {"S0", "S1"}
  /\ QuorumHeard(V2'[self])
  /\ NoOneStep(V2'[self])
  /\ LowThreshold(V2'[self], 1)
  /\ ~ LowThreshold(V2'[self], 0)
  /\ V1' = [V1 EXCEPT ![self] = "U1"]
  /\ UNCHANGED V3

UponUnderlyingUndecided(self) ==
  /\ V1[self] \in {"S0", "S1"}
  /\ QuorumHeard(V2'[self])
  /\ NoOneStep(V2'[self])
  /\ LowThreshold(V2'[self], 0)
  /\ LowThreshold(V2'[self], 1)
  /\ V1' = [V1 EXCEPT ![self] = IF V1[self] = "S0" THEN "U0" ELSE "U1"]
  /\ UNCHANGED V3

(***************************************************************************)
(* A step of a correct process: reception, combined either with one local  *)
(* transition or with no local transition at all (receive-only progress).  *)
(***************************************************************************)
Step(self) ==
  /\ Receive(self)
  /\ \/ UponV0(self)
     \/ UponV1(self)
     \/ UponOneStep0(self)
     \/ UponOneStep1(self)
     \/ UponUnderlying0(self)
     \/ UponUnderlying1(self)
     \/ UponUnderlyingUndecided(self)
     \/ UNCHANGED << V1, V3 >>

Next == \E self \in Corr : Step(self)

Spec == Init /\ [][Next]_vars

(***************************************************************************)
(* Properties.                                                             *)
(*                                                                         *)
(* Lemma 3: if a correct process decides v in one step, then no correct    *)
(* process invokes the underlying consensus with the value 1 - v.          *)
(***************************************************************************)
Lemma3_0 == (\E i \in Corr : V1[i] = "D0") => (\A j \in Corr : V1[j] /= "U1")
Lemma3_1 == (\E i \in Corr : V1[i] = "D1") => (\A j \in Corr : V1[j] /= "U0")

(***************************************************************************)
(* Lemma 4: no two correct processes decide differently.                   *)
(***************************************************************************)
Lemma4_0 == (\E i \in Corr : V1[i] = "D0") => (\A j \in Corr : V1[j] /= "D1")
Lemma4_1 == (\E i \in Corr : V1[i] = "D1") => (\A j \in Corr : V1[j] /= "D0")

(***************************************************************************)
(* One-step property: if all correct processes propose v, then no correct  *)
(* process decides 1 - v and none invokes the underlying consensus with    *)
(* 1 - v.                                                                  *)
(*                                                                         *)
(* A correct process that proposed 1 either still sits in location "V1" or *)
(* has put its vote <<i, 1>> into V3, so the unanimity of the proposals is *)
(* a state predicate; it holds either in every reachable state or in none. *)
(***************************************************************************)
AllProposed0 == \A i \in Corr : V1[i] /= "V1" /\ <<i, 1>> \notin V3
AllProposed1 == \A i \in Corr : V1[i] /= "V0" /\ <<i, 0>> \notin V3

OneStep0 == AllProposed0 => (\A i \in Corr : V1[i] \notin {"D1", "U1"})
OneStep1 == AllProposed1 => (\A i \in Corr : V1[i] \notin {"D0", "U0"})

=========================================================================
