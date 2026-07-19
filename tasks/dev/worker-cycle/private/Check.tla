------------------------------ MODULE Check ------------------------------
EXTENDS Solution
HiddenObs == <<phase>>
ReadyExists == \E p \in Proc : phase[p] = "ready"
DoneExists == \E p \in Proc : phase[p] = "done"
NoReady == ~ReadyExists
NoDone == ~DoneExists
HiddenSafety == phase \in [Proc -> {"idle", "ready", "done"}]
HiddenLiveness == \A p \in Proc : (phase[p] = "ready") ~> (phase[p] = "done")
HiddenCycleLiveness == \A p \in Proc : (phase[p] = "done") ~> (phase[p] = "idle")
HiddenRequiredFairness ==
    \A p \in Proc :
        /\ WF_HiddenObs(Start(p))
        /\ WF_HiddenObs(Finish(p))
        /\ WF_HiddenObs(Reset(p))
=============================================================================
