---------------------------- MODULE Solution ----------------------------
CONSTANT Proc
VARIABLE phase
vars == <<phase>>
TypeOK == phase \in [Proc -> {"idle", "ready", "done"}]
Init == phase \in [Proc -> {"idle", "ready", "done"}]
Start(p) == phase[p] = "idle" /\ phase' = [phase EXCEPT ![p] = "ready"]
Finish(p) == phase[p] = "ready" /\ phase' = [phase EXCEPT ![p] = "done"]
Reset(p) == phase[p] = "done" /\ phase' = [phase EXCEPT ![p] = "idle"]
Next == \E p \in Proc : Start(p) \/ Finish(p) \/ Reset(p)
Fairness == \A p \in Proc : WF_vars(Start(p)) /\ WF_vars(Finish(p)) /\ WF_vars(Reset(p))
Spec == Init /\ [][Next]_vars /\ Fairness
Safety == TypeOK
Liveness == \A p \in Proc : (phase[p] = "ready") ~> (phase[p] = "done")
=============================================================================
