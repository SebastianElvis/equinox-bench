-------------------------------- MODULE Probe --------------------------------
(* Scratch probe: sanity checks of the trace predicate O7 and of the
   enabledness of every action.  Not part of the submission. *)
EXTENDS Solution

Quiet == [V1 |-> [n \in Node |-> FALSE], V2 |-> [n \in Node |-> 0], V3 |-> FALSE]
Busy  == [V1 |-> [n \in Node |-> TRUE],  V2 |-> [n \in Node |-> 0], V3 |-> FALSE]
Msg   == [V1 |-> [n \in Node |-> FALSE], V2 |-> [n \in Node |-> 1], V3 |-> FALSE]

GoodHist == << Busy, Quiet, Quiet >>
BadHist1 == << Quiet, Busy >>
BadHist2 == << Quiet, Msg >>

(* O7 accepts traces where quiescence persists and rejects the others. *)
ProbeO7 == /\ O7(GoodHist)
           /\ ~ O7(BadHist1)
           /\ ~ O7(BadHist2)

(* Every action is enabled in some reachable state (checked by asserting the
   negation, so a violation of ProbeReach witnesses the coverage). *)
ProbeReach == /\ ~ (\E i \in Node : ENABLED A4(i))
              /\ ~ (\E i, j \in Node : ENABLED A3(i, j))
              /\ ~ (\E i \in Node : ENABLED A2(i))
              /\ ~ (ENABLED A1)
              /\ ~ V3
==============================================================================
