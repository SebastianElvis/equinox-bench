---------------------------- MODULE Solution ----------------------------
(* Counting abstraction of a simple binary Byzantine-tolerant agreement    *)
(* protocol.  Processes are represented purely through send/receive       *)
(* counters and a per-process control status; no message identities or    *)
(* ordering are modeled.                                                  *)

EXTENDS Naturals

CONSTANTS N, T, F

VARIABLES V4, V6, V5, V7, V1, V8, V2, V3

vars == <<V1, V2, V3, V4, V5, V6, V7, V8>>

ProcSet == 1 .. N

Status == {"V0", "V1", "S0", "S1", "D0", "D1", "U0", "U1", "BYZ"}

NTF == /\ N > 3 * T
       /\ T >= F
       /\ F >= 0

ASSUME N \in Nat /\ T \in Nat /\ F \in Nat
ASSUME NTF

(* -------------------------------------------------------------------- *)
(* Initial states                                                       *)
(* -------------------------------------------------------------------- *)

Init ==
  /\ V8 \in [ProcSet -> {"V0", "V1"}]
  /\ V4 = 0
  /\ V6 = 0
  /\ V5 = 0
  /\ V7 = 0
  /\ V1 = 0
  /\ V2 = [i \in ProcSet |-> 0]
  /\ V3 = [i \in ProcSet |-> 0]

(* All correct processes start with proposal zero / proposal one. *)
A3 == \A i \in ProcSet : V8[i] = "V0"
A4 == \A i \in ProcSet : V8[i] = "V1"

(* -------------------------------------------------------------------- *)
(* Actions                                                              *)
(* -------------------------------------------------------------------- *)

(* Proposal broadcast: a process moves from its initial value to the    *)
(* corresponding "sent" status and bumps the matching correct counter.  *)
A5(i) ==
  \/ /\ V8[i] = "V0"
     /\ V8' = [V8 EXCEPT ![i] = "S0"]
     /\ V4' = V4 + 1
     /\ UNCHANGED <<V1, V2, V3, V5, V6, V7>>
  \/ /\ V8[i] = "V1"
     /\ V8' = [V8 EXCEPT ![i] = "S1"]
     /\ V6' = V6 + 1
     /\ UNCHANGED <<V1, V2, V3, V4, V5, V7>>

(* Receiving: a process may register another zero or one proposal as    *)
(* long as it has not already accounted for every zero/one send from    *)
(* correct plus failed processes.  The source model also allows an      *)
(* explicit no-op receive step when the local tallies already match the *)
(* counts contributed by correct processes.                             *)
A6(i) ==
  \/ /\ V2[i] < V4 + V5
     /\ V2' = [V2 EXCEPT ![i] = V2[i] + 1]
     /\ UNCHANGED <<V1, V3, V4, V5, V6, V7, V8>>
  \/ /\ V3[i] < V6 + V7
     /\ V3' = [V3 EXCEPT ![i] = V3[i] + 1]
     /\ UNCHANGED <<V1, V2, V4, V5, V6, V7, V8>>
  \/ /\ V2[i] = V4
     /\ V3[i] = V6
     /\ UNCHANGED vars

(* Decision: once enough messages have arrived, a sent proposal either  *)
(* becomes a firm decision (if its own value has quorum support) or     *)
(* falls back to the "uncertain" status of that value.                  *)
A1(i) ==
  \/ /\ V8[i] = "S0"
     /\ V2[i] + V3[i] >= N - T
     /\ IF V2[i] >= N - T
          THEN V8' = [V8 EXCEPT ![i] = "D0"]
          ELSE V8' = [V8 EXCEPT ![i] = "U0"]
     /\ UNCHANGED <<V1, V2, V3, V4, V5, V6, V7>>
  \/ /\ V8[i] = "S1"
     /\ V2[i] + V3[i] >= N - T
     /\ IF V3[i] >= N - T
          THEN V8' = [V8 EXCEPT ![i] = "D1"]
          ELSE V8' = [V8 EXCEPT ![i] = "U1"]
     /\ UNCHANGED <<V1, V2, V3, V4, V5, V6, V7>>

(* Failure: process i is turned Byzantine.  The counter bookkeeping is  *)
(* asymmetric in the pinned source: from status "V0" the failed-zero    *)
(* counter is bumped normally, but from status "V1" the transition only *)
(* requires a stale relationship between the old counters and leaves    *)
(* the next failed-one counter unconstrained.  This oddity is preserved *)
(* verbatim rather than "fixed".                                        *)
A2(i) ==
  /\ V1 < F
  /\ V8[i] # "BYZ"
  /\ V8' = [V8 EXCEPT ![i] = "BYZ"]
  /\ V1' = V1 + 1
  /\ \/ /\ V8[i] = "V0"
        /\ V5' = V5 + 1
        /\ V7' = V7
     \/ /\ V8[i] = "V1"
        /\ V5 = V7 + 1
        /\ V5' = V5
        /\ V7' \in 0 .. F
  /\ UNCHANGED <<V4, V6, V2, V3>>

(* -------------------------------------------------------------------- *)
(* Next-state relation and fairness                                     *)
(* -------------------------------------------------------------------- *)

Next ==
  \E i \in ProcSet :
    \/ A6(i)
    \/ A5(i)
    \/ A1(i)
    \/ A2(i)
    \/ UNCHANGED vars

Spec ==
  /\ Init
  /\ [][Next]_vars
  /\ WF_vars(\E i \in ProcSet : A6(i))
  /\ WF_vars(\E i \in ProcSet : A5(i))
  /\ WF_vars(\E i \in ProcSet : A1(i))

(* -------------------------------------------------------------------- *)
(* Properties                                                           *)
(* -------------------------------------------------------------------- *)

O5 ==
  /\ V8 \in [ProcSet -> Status]
  /\ V4 \in 0 .. N
  /\ V6 \in 0 .. N
  /\ V5 \in 0 .. F
  /\ V7 \in 0 .. F
  /\ V1 \in 0 .. F
  /\ V2 \in [ProcSet -> 0 .. N]
  /\ V3 \in [ProcSet -> 0 .. N]

(* No process ever reaches a fallback status or decides one. *)
O3 == [](\A i \in ProcSet : V8[i] \notin {"U0", "U1", "D1"})

(* Eventually no process is in a fallback status or has decided zero. *)
O4 == <>(\A i \in ProcSet : V8[i] \notin {"U0", "U1", "D0"})

O1 == A3 => O3
O2 == A4 => O4

=============================================================================
