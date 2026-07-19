---------------------------- MODULE Solution ----------------------------
EXTENDS FiniteSets

CONSTANT Proc
VARIABLES phase, token

vars == <<phase, token>>

TypeOK ==
    /\ phase \in [Proc -> {"idle", "waiting", "critical"}]
    /\ token \in Proc

Init ==
    /\ phase = [p \in Proc |-> "idle"]
    /\ token \in Proc

Request(p) ==
    /\ phase[p] = "idle"
    /\ phase' = [phase EXCEPT ![p] = "waiting"]
    /\ UNCHANGED token

Enter(p) ==
    /\ phase[p] = "waiting"
    /\ token = p
    /\ phase' = [phase EXCEPT ![p] = "critical"]
    /\ UNCHANGED token

Exit(p) ==
    /\ phase[p] = "critical"
    /\ phase' = [phase EXCEPT ![p] = "idle"]
    /\ UNCHANGED token

Pass(p) ==
    /\ FALSE
    /\ phase[p] = "idle"
    /\ token = p
    /\ token' \in Proc \ {p}
    /\ UNCHANGED phase

Next ==
    \E p \in Proc : Request(p) \/ Enter(p) \/ Exit(p) \/ Pass(p)

Safety ==
    /\ \A p, q \in Proc :
          (phase[p] = "critical" /\ phase[q] = "critical") => p = q
    /\ \A p \in Proc : phase[p] = "critical" => token = p

Fairness ==
    \A p \in Proc :
        /\ WF_vars(Enter(p))
        /\ WF_vars(Exit(p))
        /\ SF_vars(Pass(p))

Spec == Init /\ [][Next]_vars /\ Fairness

Liveness ==
    \A p \in Proc : (phase[p] = "waiting") ~> (phase[p] = "critical")

=============================================================================
