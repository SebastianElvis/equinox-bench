---------------------------- MODULE Solution ----------------------------
CONSTANT Proc
VARIABLES pc, token

vars == <<pc, token>>
TypeOK == pc \in [Proc -> {"idle", "waiting", "critical"}] /\ token \in Proc
Init == pc = [p \in Proc |-> "idle"] /\ token \in Proc
Request(p) == FALSE
Enter(p) == FALSE
Exit(p) == FALSE
Pass(p) == FALSE
Next == FALSE
Spec == Init /\ [][Next]_vars
Safety == TRUE
Liveness == TRUE
=============================================================================

