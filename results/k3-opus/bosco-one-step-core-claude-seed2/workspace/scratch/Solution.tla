-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Bosco: one-step asynchronous Byzantine consensus (safety core).         *)
(*                                                                         *)
(* N processes, Byzantine threshold T, and exactly F modelled faulty       *)
(* processes.  Processes 1 .. N-F are correct, processes N-F+1 .. N are    *)
(* faulty.  Faulty processes have no local state at all: they are          *)
(* represented only by the arbitrary (possibly conflicting) votes that a   *)
(* correct receiver may observe from them.                                 *)
(*                                                                         *)
(* Observable variables (names fixed by the interface):                    *)
(*                                                                         *)
(*   V1 - control location of every correct process,                       *)
(*   V2 - grow-only set of votes received by every correct process,        *)
(*   V3 - global set of votes sent by correct processes.                   *)
(*                                                                         *)
(* A vote is a pair <<sender, value>> with value in {0, 1}.                *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS N, T, F

ASSUME NTF ==
  /\ N \in Nat /\ T \in Nat /\ F \in Nat
  /\ N > 3 * T
  /\ 0 <= F /\ F <= T

Values == { 0, 1 }

Proc   == 1 .. N                (* all processes                          *)
Corr   == 1 .. N - F            (* correct processes                      *)
Faulty == N - F + 1 .. N        (* Byzantine processes, no local state    *)

Msg == Proc \X Values           (* a vote: who sent it and which value    *)

(***************************************************************************)
(* Control locations.                                                      *)
(*                                                                         *)
(*   "V0"/"V1" - proposed 0 / 1, vote not broadcast yet,                   *)
(*   "S0"/"S1" - broadcast 0 / 1, waiting,                                 *)
(*   "D0"/"D1" - decided 0 / 1 in one step,                                *)
(*   "U0"/"U1" - invoked the underlying consensus with 0 / 1.              *)
(***************************************************************************)
Location == { "V0", "V1", "S0", "S1", "D0", "D1", "U0", "U1" }

VARIABLES V1,     (* V1 \in [Corr -> Location]                  : pc      *)
          V2,     (* V2 \in [Corr -> SUBSET Msg]                : rcvd    *)
          V3      (* V3 \in SUBSET (Corr \X Values)             : sent    *)

vars == << V1, V2, V3 >>

TypeOK ==
  /\ V1 \in [ Corr -> Location ]
  /\ V2 \in [ Corr -> SUBSET Msg ]
  /\ V3 \in SUBSET (Corr \X Values)

(***************************************************************************)
(* Counting.  Thresholds count *distinct senders*, so an equivocating      *)
(* faulty sender contributes to the count of both values.                  *)
(***************************************************************************)
SendersOf(msgs)         == { m[1] : m \in msgs }
SupportersOf(msgs, v)   == { m[1] : m \in { mm \in msgs : mm[2] = v } }
NumSenders(msgs)        == Cardinality(SendersOf(msgs))
NumSupporting(msgs, v)  == Cardinality(SupportersOf(msgs, v))

(* Heard from at least N - T distinct senders. *)
Quorum(msgs) == NumSenders(msgs) >= N - T

(* Strictly more than (N + 3*T)/2 votes support v -- decide in one step.   *)
OneStepThreshold(msgs, v) == 2 * NumSupporting(msgs, v) > N + 3 * T

(* Strictly more than (N - T)/2 votes support v.                          *)
MajorityThreshold(msgs, v) == 2 * NumSupporting(msgs, v) > N - T

(* No value reaches the one-step threshold. *)
NoOneStep(msgs) ==
  /\ ~ OneStepThreshold(msgs, 0)
  /\ ~ OneStepThreshold(msgs, 1)

Init ==
  /\ V1 \in [ Corr -> { "V0", "V1" } ]   (* independent proposals         *)
  /\ V2 = [ i \in Corr |-> {} ]          (* nothing received              *)
  /\ V3 = {}                             (* nothing sent                  *)

(***************************************************************************)
(* Reception: the observations of `self' are replaced by an arbitrary      *)
(* superset of what it already holds, consistent with the votes actually   *)
(* sent by correct processes and with arbitrary votes attributed to faulty *)
(* senders (who may supply both values at once).                          *)
(***************************************************************************)
Receive(self) ==
  \E msgs \in SUBSET (V3 \cup (Faulty \X Values)) :
     /\ V2[self] \subseteq msgs
     /\ V2' = [ V2 EXCEPT ![self] = msgs ]

(***************************************************************************)
(* Local transitions.  Guards are evaluated on the *new* set of received   *)
(* votes V2'[self], i.e. reception and the local step happen together.     *)
(***************************************************************************)

(* A proposer broadcasts its value and enters the corresponding sent state.*)
UponV0(self) ==
  /\ V1[self] = "V0"
  /\ V1' = [ V1 EXCEPT ![self] = "S0" ]
  /\ V3' = V3 \cup { <<self, 0>> }

UponV1(self) ==
  /\ V1[self] = "V1"
  /\ V1' = [ V1 EXCEPT ![self] = "S1" ]
  /\ V3' = V3 \cup { <<self, 1>> }

(* One-step decision. *)
UponOneStep0(self) ==
  /\ V1[self] \in { "S0", "S1" }
  /\ Quorum(V2'[self])
  /\ OneStepThreshold(V2'[self], 0)
  /\ V1' = [ V1 EXCEPT ![self] = "D0" ]
  /\ UNCHANGED V3

UponOneStep1(self) ==
  /\ V1[self] \in { "S0", "S1" }
  /\ Quorum(V2'[self])
  /\ OneStepThreshold(V2'[self], 1)
  /\ V1' = [ V1 EXCEPT ![self] = "D1" ]
  /\ UNCHANGED V3

(* Exactly one value passes the lower threshold: hand that value over to   *)
(* the underlying consensus.  One-step decisions have priority.            *)
UponUnderlying0(self) ==
  /\ V1[self] \in { "S0", "S1" }
  /\ Quorum(V2'[self])
  /\ NoOneStep(V2'[self])
  /\ MajorityThreshold(V2'[self], 0)
  /\ ~ MajorityThreshold(V2'[self], 1)
  /\ V1' = [ V1 EXCEPT ![self] = "U0" ]
  /\ UNCHANGED V3

UponUnderlying1(self) ==
  /\ V1[self] \in { "S0", "S1" }
  /\ Quorum(V2'[self])
  /\ NoOneStep(V2'[self])
  /\ MajorityThreshold(V2'[self], 1)
  /\ ~ MajorityThreshold(V2'[self], 0)
  /\ V1' = [ V1 EXCEPT ![self] = "U1" ]
  /\ UNCHANGED V3

(* Both values pass the lower threshold and none the one-step threshold:   *)
(* the process is undecided and hands its own proposal over to the         *)
(* underlying consensus.                                                   *)
UponUnderlyingUndecided(self) ==
  /\ V1[self] \in { "S0", "S1" }
  /\ Quorum(V2'[self])
  /\ NoOneStep(V2'[self])
  /\ MajorityThreshold(V2'[self], 0)
  /\ MajorityThreshold(V2'[self], 1)
  /\ V1' = [ V1 EXCEPT ![self] = IF V1[self] = "S0" THEN "U0" ELSE "U1" ]
  /\ UNCHANGED V3

(***************************************************************************)
(* A step of a correct process: reception together with at most one local  *)
(* transition (receive-only progress is allowed).                          *)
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

(* No fairness: this is a safety-focused finite model. *)
Spec == Init /\ [][Next]_vars

(***************************************************************************)
(* Properties.                                                             *)
(***************************************************************************)

Decided(v)    == \E i \in Corr : V1[i] = IF v = 0 THEN "D0" ELSE "D1"
Underlying(v) == \E i \in Corr : V1[i] = IF v = 0 THEN "U0" ELSE "U1"

(* Lemma 3: if a correct process decides v in one step, then no correct    *)
(* process hands 1 - v over to the underlying consensus.                   *)
Lemma3_0 == Decided(0) => ~ Underlying(1)
Lemma3_1 == Decided(1) => ~ Underlying(0)

(* Lemma 4: no two correct processes decide differently.                   *)
Lemma4_0 == Decided(0) => ~ Decided(1)
Lemma4_1 == Decided(1) => ~ Decided(0)

(* One-step property: if all correct processes propose the same value v,   *)
(* then no correct process ever decides 1 - v and none ever hands 1 - v    *)
(* over to the underlying consensus.                                       *)
OneStep0 ==
  (\A i \in Corr : V1[i] = "V0") => [] (\A i \in Corr : V1[i] \notin { "D1", "U1" })

OneStep1 ==
  (\A i \in Corr : V1[i] = "V1") => [] (\A i \in Corr : V1[i] \notin { "D0", "U0" })

=================================================================================
