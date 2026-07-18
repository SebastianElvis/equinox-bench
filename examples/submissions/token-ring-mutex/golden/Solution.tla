---------------------------- MODULE Solution ----------------------------
EXTENDS FiniteSets

CONSTANT Proc
VARIABLES pc, token

vars == <<pc, token>>

TypeOK ==
    /\ pc \in [Proc -> {"idle", "waiting", "critical"}]
    /\ token \in Proc

Init ==
    /\ pc = [p \in Proc |-> "idle"]
    /\ token \in Proc

Request(p) ==
    /\ pc[p] = "idle"
    /\ pc' = [pc EXCEPT ![p] = "waiting"]
    /\ UNCHANGED token

Enter(p) ==
    /\ pc[p] = "waiting"
    /\ token = p
    /\ pc' = [pc EXCEPT ![p] = "critical"]
    /\ UNCHANGED token

Exit(p) ==
    /\ pc[p] = "critical"
    /\ pc' = [pc EXCEPT ![p] = "idle"]
    /\ UNCHANGED token

Pass(p) ==
    /\ pc[p] = "idle"
    /\ token = p
    /\ token' \in Proc \ {p}
    /\ UNCHANGED pc

Next ==
    \E p \in Proc : Request(p) \/ Enter(p) \/ Exit(p) \/ Pass(p)

Safety ==
    /\ \A p, q \in Proc :
          (pc[p] = "critical" /\ pc[q] = "critical") => p = q
    /\ \A p \in Proc : pc[p] = "critical" => token = p

Fairness ==
    \A p \in Proc :
        /\ WF_vars(Enter(p))
        /\ WF_vars(Exit(p))
        /\ SF_vars(Pass(p))

Spec == Init /\ [][Next]_vars /\ Fairness

Liveness ==
    \A p \in Proc : (pc[p] = "waiting") ~> (pc[p] = "critical")

=============================================================================
