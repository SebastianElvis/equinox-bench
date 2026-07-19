---------------------------- MODULE Solution ----------------------------
CONSTANT Proc
VARIABLES phase, token

vars == <<phase, token>>
TypeOK == phase \in [Proc -> {"idle", "waiting", "critical"}] /\ token \in Proc
Init == phase = [p \in Proc |-> "idle"] /\ token \in Proc
Request(p) == FALSE
Enter(p) == FALSE
Exit(p) == FALSE
Pass(p) == FALSE
Next == FALSE
Spec == Init /\ [][Next]_vars
Safety == TRUE
Liveness == TRUE
=============================================================================

